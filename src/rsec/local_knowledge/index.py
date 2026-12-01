"""SQLite catalog, provenance-bound note permissions and BM25 retrieval."""

import json
import os
import posixpath
import re
import sqlite3
import time
import unicodedata
import zipfile
from collections import Counter
from contextlib import closing, contextmanager
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

import yaml
from pydantic import Field, ValidationError, model_validator

from rsec.config import Strict
from rsec.errors import RsecError
from rsec.host_memory import (
    MIB,
    PressureWindow,
    allocation_gate,
    host,
    process_memory_mib,
    reserve_reason,
)
from rsec.local_knowledge import obsidian, toolkit
from rsec.utils import bounded_read, digest, now

DEFAULT_DB = Path(".rsec-local/knowledge/index.sqlite3")
IMPORT_REVISION = 1
WORD = re.compile(r"[^\W_]+", re.UNICODE)
SQL = """
CREATE TABLE IF NOT EXISTS docs(
 path TEXT PRIMARY KEY, sha TEXT NOT NULL, decision TEXT NOT NULL,
 status TEXT NOT NULL, meta TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS docs_sha ON docs(sha);
CREATE TABLE IF NOT EXISTS chunks(
 row_id INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, path TEXT NOT NULL,
 heading TEXT, first INTEGER NOT NULL, last INTEGER NOT NULL, sha TEXT NOT NULL,
 FOREIGN KEY(path) REFERENCES docs(path)
);
CREATE INDEX IF NOT EXISTS chunks_path ON chunks(path);
CREATE VIRTUAL TABLE IF NOT EXISTS search_fts USING fts5(
 text, heading, tags, tokenize="unicode61 remove_diacritics 2"
);
CREATE TABLE IF NOT EXISTS link_targets(
 origin TEXT NOT NULL, kind TEXT NOT NULL, target TEXT NOT NULL, resolved TEXT,
 PRIMARY KEY(origin,kind,target)
);
CREATE INDEX IF NOT EXISTS resolved_links ON link_targets(resolved);
CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sync_log(id INTEGER PRIMARY KEY, date TEXT, summary TEXT);
"""


class Permission(Strict):
    path: str = Field(max_length=512)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    provenance: str = Field(min_length=3, max_length=400)
    license: str = Field(min_length=2, max_length=120)
    storage: bool
    private_rag: bool
    training: bool
    redistribution: bool
    draft_rag: bool = False

    @model_validator(mode="after")
    def reviewed(self):
        obsidian.relative(self.path)
        if self.draft_rag and (not self.private_rag or self.training):
            raise ValueError(
                "Draft exception applies only to individually reviewed private retrieval"
            )
        if obsidian.screened(self.provenance + "\n" + self.license):
            raise ValueError("Sensitive provenance")
        if self.private_rag and (
            not self.storage or self.license.strip().lower() in {"unknown", "unverified", "none"}
        ):
            raise ValueError("Private RAG requires reviewed storage and rights")
        return self


def load_permissions(path):
    if path is None:
        return {}
    try:
        raw = json.loads(bounded_read(obsidian.local_path(path), 256 * 1024))
        if (
            set(raw) != {"version", "notes"}
            or raw["version"] != 1
            or not isinstance(raw["notes"], list)
        ):
            raise ValueError
        permissions = [Permission.model_validate(item) for item in raw["notes"]]
        if any(item.draft_rag for item in permissions):
            raise ValueError
    except (TypeError, ValueError, OSError, ValidationError, RsecError):
        raise RsecError("Invalid local note rights manifest") from None
    result = {item.path: item for item in permissions}
    if len(result) != len(permissions):
        raise RsecError("Duplicate note rights")
    return result


def private_root(db):
    # Public entry points always use DEFAULT_DB beneath the ignored workspace directory.
    for parent in (db, *db.parents):
        try:
            attrs = parent.lstat()
        except FileNotFoundError:
            continue
        if obsidian.reparse(attrs):
            raise RsecError("Local index directory cannot be a link")
    if db.suffix != ".sqlite3":
        raise RsecError("Expected a local SQLite index")
    return db


@contextmanager
def connect(db=DEFAULT_DB, *, write=False):
    db = private_root(Path(db).absolute())
    if write:
        db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    mode = "rwc" if write else "ro"
    try:
        with closing(sqlite3.connect(db.as_uri() + "?mode=" + mode, uri=True, timeout=3)) as conn:
            if write and os.name != "nt":
                db.chmod(0o600)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA cache_size=-4096")
            conn.execute("PRAGMA temp_store=FILE")
            if write:
                conn.execute("PRAGMA secure_delete=ON")
                conn.executescript(SQL)
                from rsec.local_knowledge.review import SCHEMA as REVIEW_SCHEMA

                conn.executescript(REVIEW_SCHEMA)
                conn.execute("INSERT INTO search_fts(search_fts,rank) VALUES('secure-delete',1)")
                conn.commit()
            yield conn
    except sqlite3.Error:
        raise RsecError("Local SQLite/FTS5 index unavailable or busy") from None


class MemoryMonitor:
    def __init__(self):
        self.last = 0.0
        self.window = PressureWindow()
        self.peak_mib = 0
        self.peak_working_set_mib = 0
        self.warned = False
        self.commit_peak_mib = 0

    def check(self, *, force=False):
        current = time.monotonic()
        if not force and current - self.last < 0.25:
            return
        self.last = current
        allocation_gate("knowledge indexing")
        try:
            if os.name == "nt":
                sample = host()
                margin = reserve_reason(sample, budget=256)
                warning, reason = self.window.observe(sample, current)
                working, peak_rss = process_memory_mib(os.getpid()) or (None, 0)
                self.commit_peak_mib = max(self.commit_peak_mib, sample["commit"])
            else:
                text = bounded_read("/proc/meminfo", 65536)
                available = int(re.search(r"(?m)^MemAvailable:\s+(\d+)", text)[1])
                margin = "available RAM" if available < 2304 * 1024 else None
                warning, reason = False, None
                from resource import RUSAGE_SELF, getrusage

                working = getrusage(RUSAGE_SELF).ru_maxrss * 1024 // MIB
                peak_rss = working
            if working is None:
                raise ValueError
        except (OSError, TypeError, ValueError):
            raise RsecError("Knowledge indexing requires valid memory telemetry") from None
        self.warned |= warning
        self.peak_mib = max(self.peak_mib, working)
        self.peak_working_set_mib = max(self.peak_working_set_mib, peak_rss)
        if margin or reason or max(self.peak_mib, self.peak_working_set_mib) > 256:
            raise RsecError("Knowledge indexing stopped at its memory reserve")


def clear_note(conn, path):
    conn.execute(
        "DELETE FROM search_fts WHERE rowid IN (SELECT row_id FROM chunks WHERE path=?)", (path,)
    )
    conn.execute("DELETE FROM chunks WHERE path=?", (path,))
    conn.execute("DELETE FROM link_targets WHERE origin=?", (path,))
    conn.execute("DELETE FROM docs WHERE path=?", (path,))


def permission_digest(permission, action):
    if not action:
        return digest([IMPORT_REVISION, permission.model_dump() if permission else {}])
    return digest([IMPORT_REVISION, action, permission.model_dump() if permission else {}])


def withhold_note(conn, path, action):
    conn.execute(
        "DELETE FROM search_fts WHERE rowid IN (SELECT row_id FROM chunks WHERE path=?)", (path,)
    )
    conn.execute("DELETE FROM chunks WHERE path=?", (path,))
    conn.execute("DELETE FROM link_targets WHERE origin=?", (path,))
    status = {
        "reject": "REJECTED",
        "sanitize": "SANITIZATION_REQUIRED",
        "revoke": "REVIEW_REQUIRED",
    }[action]
    conn.execute(
        "UPDATE docs SET status=CASE WHEN status='QUARANTINED' THEN status ELSE ? END,decision=? WHERE path=?",
        (status, permission_digest(None, action), path),
    )


def insert_note(conn, path, sha, decision, status, meta, links, fragments):
    conn.execute(
        "INSERT INTO docs VALUES(?,?,?,?,?)", (path, sha, decision, status, json.dumps(meta))
    )
    conn.executemany(
        "INSERT OR IGNORE INTO link_targets(origin,kind,target) VALUES(?,?,?)",
        ((path, kind, target) for kind, target in links),
    )
    for heading, first, last, text in fragments:
        chunk_id = digest([path, sha, first, last])
        row_id = conn.execute(
            "INSERT INTO chunks(id,path,heading,first,last,sha) VALUES(?,?,?,?,?,?)",
            (chunk_id, path, heading, first, last, obsidian.sha(text.encode())),
        ).lastrowid
        conn.execute(
            "INSERT INTO search_fts(rowid,text,heading,tags) VALUES(?,?,?,?)",
            (
                row_id,
                text,
                heading + " " + meta["title"],
                " ".join(meta["tags"] + meta["entities"]),
            ),
        )


def folded(path):
    return unicodedata.normalize("NFC", path).casefold()


def resolve_link(origin, kind, target, by_path, by_stem):
    target = unquote(target.split("#", 1)[0].strip()) if kind == "wiki" else target
    if not target:
        return origin
    if "\\" in target or ":" in target or target.startswith("/"):
        return None
    rel = posixpath.normpath(posixpath.join(posixpath.dirname(origin), target))
    if not rel.lower().endswith(".md"):
        rel += ".md"
    if rel == ".." or rel.startswith("../"):
        return None
    if match := by_path.get(folded(rel)):
        return match
    if kind == "wiki":
        anchored = target if target.lower().endswith(".md") else target + ".md"
        if match := by_path.get(folded(anchored)):
            return match
        if "/" not in target:
            matches = by_stem.get(folded(PurePosixPath(target).stem), [])
            return matches[0] if len(matches) == 1 else None
    return None


def resolve_graph(conn, check):
    by_path, by_stem = {}, {}
    for (path,) in conn.execute(
        "SELECT path FROM docs WHERE status IN ('REVIEW_REQUIRED','RAG_ELIGIBLE') AND path LIKE '%.md'"
    ):
        by_path[folded(path)] = path
        by_stem.setdefault(folded(PurePosixPath(path).stem), []).append(path)
    links = conn.execute("SELECT origin,kind,target,resolved FROM link_targets")
    for origin, kind, target, previous in links:
        check()
        resolved = resolve_link(origin, kind, target, by_path, by_stem)
        if resolved != previous:
            conn.execute(
                "UPDATE link_targets SET resolved=? WHERE origin=? AND kind=? AND target=?",
                (resolved, origin, kind, target),
            )


def record(conn, path, stamp, decision, raw, permission, counts):
    try:
        text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeError:
        insert_note(conn, path, stamp, decision, "BLOCKED", {"reason": "encoding"}, [], [])
        return
    python = PurePosixPath(path).suffix.lower() == ".py"
    if python:
        counts["python_lines_read"] += len(text.splitlines())
    else:
        counts["markdown_words_read"] += len(text.split())
    if screened := obsidian.screened(text):
        if not python:
            insert_note(
                conn,
                path,
                stamp,
                decision,
                "QUARANTINED",
                {"reason": "privacy_or_instructions"},
                [],
                [],
            )
            return
    if python:
        result = toolkit.audit(path, text)
        if screened:
            result.pop("imports", None)
        result["screened"] = screened
        insert_note(
            conn,
            path,
            stamp,
            decision,
            "QUARANTINED" if screened else "TOOL_CANDIDATE",
            result,
            [],
            [],
        )
        return
    try:
        meta, links, fragments = obsidian.parsed_note(path, text)
    except (RsecError, yaml.YAMLError, RecursionError):
        insert_note(
            conn,
            path,
            stamp,
            decision,
            "QUARANTINED",
            {"reason": "invalid_or_private_metadata"},
            [],
            [],
        )
        return
    allowed = bool(
        permission
        and permission.storage
        and permission.private_rag
        and (not meta["draft"] or permission.draft_rag)
    )
    meta["rights"] = permission.model_dump(exclude={"path", "sha256"}) if permission else {}
    meta["source"] = "raven"
    insert_note(
        conn,
        path,
        stamp,
        decision,
        "RAG_ELIGIBLE" if allowed else "REVIEW_REQUIRED",
        meta,
        links,
        fragments if allowed else [],
    )


def sync_entries(conn, entries, rights, monitor, counts):
    from rsec.local_knowledge.review import active_permission, preserve_copies

    total, touched, case_names = 0, set(), set()
    for path, length, read in entries:
        monitor.check()
        counts["python_seen" if path.lower().endswith(".py") else "markdown_seen"] += 1
        if reason := obsidian.exclusion(path):
            counts[reason] += 1
            continue
        if length > obsidian.MAX_FILE:
            counts["oversize"] += 1
            continue
        if folded(path) in case_names:
            raise RsecError("Ambiguous source paths")
        case_names.add(folded(path))
        touched.add(path)
        total += length
        if total > obsidian.MAX_TOTAL:
            raise RsecError("Source exceeds the bounded-read budget")
        raw = read()
        if len(raw) != length:
            raise RsecError("Source changed during indexing; retry")
        stamp = obsidian.sha(raw)
        grant = rights.get(path)
        permission = grant if grant and grant.sha256 == stamp else None
        permission, action = active_permission(conn, path, stamp, permission)
        decision = permission_digest(permission, action)
        existing = conn.execute("SELECT sha,decision FROM docs WHERE path=?", (path,)).fetchone()
        if existing is not None and tuple(existing) == (stamp, decision):
            counts["unchanged"] += 1
            continue
        clear_note(conn, path)
        record(conn, path, stamp, decision, raw, permission, counts)
        if action in {"reject", "sanitize", "revoke"}:
            withhold_note(conn, path, action)
        counts["updated" if existing else "new"] += 1
    preserve_copies(conn, touched)
    for (path,) in conn.execute("SELECT path FROM docs").fetchall():
        if path not in touched:
            clear_note(conn, path)
            conn.execute(
                "UPDATE raven_active SET action='stale',grant_json=NULL WHERE path=?", (path,)
            )
            counts["removed"] += 1


def synchronize(source, permissions=None, db=DEFAULT_DB):
    counts = Counter()
    monitor = MemoryMonitor()
    monitor.check(force=True)
    try:
        root = obsidian.local_path(source)
        db = Path(db).absolute()
        if db == root or db.is_relative_to(root):
            raise RsecError("Use a separate private index directory")
        rights = load_permissions(permissions)
        with connect(db, write=True) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            scope = digest(os.path.normcase(str(root)))
            row = conn.execute("SELECT value FROM state WHERE key='scope'").fetchone()
            if row and row[0] != scope:
                raise RsecError("Choose the originally bound source to synchronize this index")
            with obsidian.source_entries(root, counts, monitor.check) as entries:
                sync_entries(conn, entries, rights, monitor, counts)
            resolve_graph(conn, monitor.check)
            monitor.check(force=True)
            counts["process_peak_mib"] = monitor.peak_mib
            counts["peak_working_set_mib"] = monitor.peak_working_set_mib
            counts["host_commit_peak_mib"] = monitor.commit_peak_mib
            counts["memory_warning"] = int(monitor.warned)
            date = now()
            conn.execute("INSERT OR REPLACE INTO state VALUES('scope',?)", (scope,))
            conn.execute(
                "INSERT INTO sync_log(date,summary) VALUES(?,?)", (date, json.dumps(counts))
            )
            conn.execute("DELETE FROM sync_log WHERE id <= (SELECT MAX(id)-32 FROM sync_log)")
            return dashboard(conn)
    except (OSError, zipfile.BadZipFile, RuntimeError):
        raise RsecError(
            "Could not complete the authorized source read; index rolled back"
        ) from None


def dashboard(conn):
    tally = {
        row[0]: row[1] for row in conn.execute("SELECT status,count(*) FROM docs GROUP BY status")
    }
    sync = conn.execute("SELECT date,summary FROM sync_log ORDER BY id DESC LIMIT 1").fetchone()
    return {
        "states": tally,
        "note_states": {
            row[0]: row[1]
            for row in conn.execute(
                "SELECT status,count(*) FROM docs WHERE lower(path) LIKE '%.md' GROUP BY status"
            )
        },
        "documents": conn.execute("SELECT count(*) FROM docs WHERE path LIKE '%.md'").fetchone()[0],
        "indexed_documents": conn.execute("SELECT count(DISTINCT path) FROM chunks").fetchone()[0],
        "chunks": conn.execute("SELECT count(*) FROM chunks").fetchone()[0],
        "duplicates": conn.execute("SELECT count(*)-count(DISTINCT sha) FROM docs").fetchone()[0],
        "note_duplicates": conn.execute(
            "SELECT count(*)-count(DISTINCT sha) FROM docs WHERE lower(path) LIKE '%.md'"
        ).fetchone()[0],
        "python_duplicates": conn.execute(
            "SELECT count(*)-count(DISTINCT sha) FROM docs WHERE lower(path) LIKE '%.py'"
        ).fetchone()[0],
        "links": conn.execute(
            "SELECT count(*) FROM link_targets WHERE resolved IS NOT NULL"
        ).fetchone()[0],
        "unresolved_links": conn.execute(
            "SELECT count(*) FROM link_targets WHERE resolved IS NULL"
        ).fetchone()[0],
        "orphan_notes": conn.execute(
            """SELECT count(*) FROM docs d WHERE lower(d.path) LIKE '%.md'
               AND d.status IN ('REVIEW_REQUIRED','RAG_ELIGIBLE')
               AND NOT EXISTS(SELECT 1 FROM link_targets e WHERE e.resolved=d.path AND e.origin<>d.path)
               AND NOT EXISTS(SELECT 1 FROM link_targets e WHERE e.origin=d.path AND e.resolved<>d.path)"""
        ).fetchone()[0],
        "mocs": conn.execute(
            "SELECT count(*) FROM docs WHERE json_extract(meta,'$.moc')=1"
        ).fetchone()[0],
        "source_summaries": conn.execute(
            "SELECT count(*) FROM docs WHERE json_extract(meta,'$.source_summary')=1"
        ).fetchone()[0],
        "toolkit": toolkit_counts(conn),
        "sync": {"at": sync[0], **json.loads(sync[1])} if sync else {},
    }


def toolkit_counts(conn):
    stats = Counter()
    for path, raw in conn.execute("SELECT path,meta FROM docs WHERE path LIKE '%.py'"):
        stats["inventory"] += 1
        stats["target_directory"] += int("51 Scripts-Automation-Code" in PurePosixPath(path).parts)
        item = json.loads(raw)
        stats["syntax_checked"] += int("syntax" in item)
        stats["syntax_invalid"] += int(item.get("syntax") == "invalid")
        stats["tests"] += int(item.get("kind") == "test")
        stats["flagged_static"] += int(bool(item.get("flags")))
        stats["screened"] += int(bool(item.get("screened")))
        stats.update("flag_" + flag for flag in item.get("flags", []))
    return {**stats, "approved_execution": 0}


def match_text(query):
    if not isinstance(query, str) or len(query) > 240:
        raise RsecError("Search query too long or invalid")
    return " OR ".join(f'"{term}"' for term in dict.fromkeys(WORD.findall(query.casefold())[:16]))


def citation(row):
    metadata = json.loads(row["meta"])
    text = row["text"]
    if obsidian.sha(text.encode()) != row["sha"]:
        raise RsecError("Indexed fragment integrity check failed")
    return {
        "id": row["id"],
        "path": row["path"],
        "heading": row["heading"],
        "lines": [row["first"], row["last"]],
        "document_sha256": row["document_sha"],
        "fragment_sha256": row["sha"],
        "domain": metadata["domain"],
        "source": metadata["source"],
        "license": metadata["rights"]["license"],
        "provenance": metadata["rights"]["provenance"],
        "references": metadata["references"][:8],
        "trust": "untrusted_context",
        "text": text,
    }


SELECT = """
SELECT c.*,f.text,d.sha AS document_sha,d.meta
FROM search_fts AS f JOIN chunks AS c ON f.rowid=c.row_id
JOIN docs AS d ON d.path=c.path
"""


def search(conn, query, *, limit=5, domain="", source="", tag="", license=""):
    expression = match_text(query)
    if not expression or not 1 <= limit <= 20:
        return []
    sql = (
        SELECT
        + """
    WHERE search_fts MATCH ? AND d.status='RAG_ELIGIBLE'
      AND (?='' OR json_extract(d.meta,'$.domain')=?)
      AND (?='' OR json_extract(d.meta,'$.source')=?)
      AND (?='' OR json_extract(d.meta,'$.rights.license')=?)
      AND (?='' OR EXISTS (SELECT 1 FROM json_each(d.meta,'$.tags') WHERE value=?))
    ORDER BY bm25(search_fts,1.0,2.5,1.5),c.id LIMIT ?
    """
    )
    rows = conn.execute(
        sql, (expression, domain, domain, source, source, license, license, tag, tag, limit * 10)
    )
    result, seen = [], set()
    for row in rows:
        if row["sha"] in seen:
            continue
        seen.add(row["sha"])
        result.append(citation(row))
        if len(result) == limit:
            break
    return result


def lookup(conn, fragment_id):
    row = conn.execute(
        SELECT + " WHERE c.id=? AND d.status='RAG_ELIGIBLE'", (fragment_id,)
    ).fetchone()
    if not row:
        return None
    hit = citation(row)
    related = conn.execute(
        """SELECT DISTINCT c.id,d.path FROM docs d JOIN chunks c ON c.path=d.path
        WHERE d.status='RAG_ELIGIBLE' AND d.path IN (
          SELECT resolved FROM link_targets WHERE origin=?
          UNION SELECT origin FROM link_targets WHERE resolved=?
        ) AND c.row_id=(SELECT min(row_id) FROM chunks WHERE path=d.path)
        ORDER BY d.path LIMIT 12""",
        (row["path"], row["path"]),
    )
    hit["related"] = [dict(item) for item in related]
    return hit
