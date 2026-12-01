"""Hash-bound Raven review events and locally supplied sanitized revisions."""

import ipaddress
import json
import os
import re
from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path, PurePosixPath

from rsec.data import EMAIL, IP, PHONE, POISON, SECRET
from rsec.datasets.review_security import sign_payload, verify_payload
from rsec.errors import RsecError
from rsec.local_knowledge import index, obsidian, taxonomy
from rsec.utils import bounded_read, digest

PRIORITY_FILE = "review-priorities.json"
BATCH = 12
DERIVED = ".rsec-derived/"
REVIEW_POLICY = "rsec-knowledge-rights-1"
SCHEMA = """
CREATE TABLE IF NOT EXISTS raven_actions(
 id INTEGER PRIMARY KEY, event_id TEXT UNIQUE NOT NULL, path TEXT NOT NULL, sha TEXT NOT NULL,
 event TEXT NOT NULL, signature TEXT NOT NULL, key_sha TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS raven_actions_path ON raven_actions(path,id);
CREATE TABLE IF NOT EXISTS raven_active(
 path TEXT PRIMARY KEY, sha TEXT NOT NULL, action TEXT NOT NULL, grant_json TEXT
);
CREATE TABLE IF NOT EXISTS raven_copies(
 path TEXT PRIMARY KEY, original TEXT NOT NULL, parent_sha TEXT NOT NULL, body TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS raven_topics(path TEXT NOT NULL, sha TEXT NOT NULL, topic TEXT NOT NULL, PRIMARY KEY(path,sha));
"""

DOCUMENTATION_NETWORKS = tuple(
    ipaddress.ip_network(network)
    for network in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")
)
PRIVATE_NETWORKS = tuple(
    ipaddress.ip_network(network) for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)


def decode(raw):
    return raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")


def verify_scope(conn, vault):
    if not vault:
        raise RsecError("Select the bound vault when opening the local review")
    root = obsidian.local_path(vault)
    scope = conn.execute("SELECT value FROM state WHERE key='scope'").fetchone()
    if not root.is_dir() or not scope or scope[0] != digest(os.path.normcase(str(root))):
        raise RsecError("Selected review source differs from the imported vault")
    return root


def read_original(root, path, stamp):
    rel = obsidian.relative(path)
    target = obsidian.local_path(root / rel)
    info = target.lstat()
    if obsidian.exclusion(rel) or info.st_size > obsidian.MAX_FILE or not target.is_file():
        raise RsecError("Note is outside the admitted review scope")
    raw = obsidian.read_file(target, info)
    if obsidian.sha(raw) != stamp:
        raise RsecError("Note changed. Synchronize the vault and review the current revision")
    return raw


def read_review(conn, vault, row):
    root = verify_scope(conn, vault)
    path = row["path"]
    if not path.startswith(DERIVED):
        return read_original(root, path, row["sha"])
    copy = conn.execute(
        "SELECT original,parent_sha,body FROM raven_copies WHERE path=?", (path,)
    ).fetchone()
    if not copy:
        raise RsecError("Sanitized revision missing")
    read_original(root, copy["original"], copy["parent_sha"])
    raw = copy["body"].encode("utf-8")
    if obsidian.sha(raw) != row["sha"]:
        raise RsecError("Sanitized revision changed")
    return raw


def reasons(text, stored):
    labels = set()
    if SECRET.search(text) or obsidian.EXTRA_SENSITIVE.search(text):
        labels.add("possible_credential_syntax")
    if POISON.search(text):
        labels.add("embedded_instruction")
    if EMAIL.search(text):
        labels.add("possible_contact")
    if IP.search(text):
        labels.add("address_literal")
        for match in IP.finditer(text):
            try:
                address = ipaddress.ip_address(match[0])
            except ValueError:
                labels.add("address_invalid_syntax")
                continue
            if any(address in block for block in DOCUMENTATION_NETWORKS):
                labels.add("address_documentation")
            elif any(address in block for block in PRIVATE_NETWORKS):
                labels.add("address_private_scope_unverified")
            elif address.is_global:
                labels.add("address_global_context_unverified")
            else:
                labels.add("address_special_use")
    digits = re.sub(r"\b(?:CVE-\d{4}-\d{4,10}|CWE-\d{1,5}|\d{4}-\d{2}-\d{2})\b", "", text)
    if PHONE.search(digits):
        labels.add("possible_numeric_identifier")
    if re.search(
        r"\b(?:example\.(?:org|com|net)|localhost|192\.0\.2\.\d+|198\.51\.100\.\d+|203\.0\.113\.\d+)\b",
        text,
        re.I,
    ):
        labels.add("example_marker_present")
    if re.search(r"(?i)\b[cdg]:\\users\\|/home/[^/\s]+/|/Users/[^/\s]+/", text):
        labels.add("private_path_pattern")
    if obsidian.DANGEROUS_META.search(text):
        labels.add("private_or_customer_label")
    if stored == "invalid_or_private_metadata":
        labels.add("metadata_review")
    return sorted(labels or {"manual_privacy_review"})


def propose_documentation_redaction(text):
    """Allow only unambiguous RFC documentation addresses in an optional local preview."""
    if "address_documentation" not in reasons(text, None):
        return ""

    def replace(match):
        try:
            address = ipaddress.ip_address(match[0])
        except ValueError:
            return match[0]
        if any(address in network for network in DOCUMENTATION_NETWORKS):
            return "[dirección de documentación]"
        return match[0]

    result = IP.sub(replace, text)
    if obsidian.screened(result) or len(result) > 24000 or DANGEROUS_REDACTION.search(result):
        return ""
    return result


DANGEROUS_REDACTION = re.compile(
    r"\b(?:exploit|exfiltra|password|credencial|contraseña|confidencial|salto de seguridad|bypass)\b",
    re.I,
)


def quarantine_audit(conn, vault):
    root = verify_scope(conn, vault)
    monitor = index.MemoryMonitor()
    monitor.check(force=True)
    tallies, escaped, rows = Counter(), 0, {}
    for row in conn.execute(
        "SELECT * FROM docs WHERE status='QUARANTINED' AND lower(path) LIKE '%.md'"
    ):
        monitor.check()
        try:
            labels = reasons(
                decode(read_original(root, row["path"], row["sha"])),
                json.loads(row["meta"]).get("reason"),
            )
        except (OSError, RsecError, UnicodeError):
            escaped += 1
            continue
        key = digest(row["path"])
        tallies.update(labels)
        rows[key] = labels
    monitor.check(force=True)
    return rows, {
        "motives": dict(tallies),
        "changed_or_unreadable": escaped,
        "process_peak_mib": monitor.peak_mib,
        "peak_working_set_mib": monitor.peak_working_set_mib,
    }


def action_for(conn, path):
    return conn.execute(
        "SELECT sha,action,grant_json FROM raven_active WHERE path=?", (path,)
    ).fetchone()


def active_permission(conn, path, stamp, fallback):
    active = action_for(conn, path)
    if not active:
        return fallback, ""
    if active["sha"] != stamp:
        # Tombstone prevents resurrecting an older legacy permission after editing.
        conn.execute(
            "UPDATE raven_active SET sha=?,action='stale',grant_json=NULL WHERE path=?",
            (stamp, path),
        )
        return None, "stale"
    return (
        index.Permission.model_validate_json(active["grant_json"]) if active["grant_json"] else None
    ), active["action"]


def preserve_copies(conn, touched):
    for row in conn.execute("SELECT path,original,parent_sha FROM raven_copies").fetchall():
        parent = conn.execute("SELECT sha FROM docs WHERE path=?", (row["original"],)).fetchone()
        if row["original"] not in touched or not parent or parent[0] != row["parent_sha"]:
            index.clear_note(conn, row["path"])
            conn.execute("DELETE FROM raven_copies WHERE path=?", (row["path"],))
            conn.execute(
                "UPDATE raven_active SET action='stale',grant_json=NULL WHERE path=?",
                (row["path"],),
            )
        else:
            touched.add(row["path"])


def priorities(conn):
    database = Path(conn.execute("PRAGMA database_list").fetchone()[2])
    path = database.parent / PRIORITY_FILE
    if not path.exists():
        return []
    try:
        names = json.loads(bounded_read(obsidian.local_path(path), 8192))
        if not isinstance(names, list) or len(names) > 64:
            raise ValueError
        if any(
            not isinstance(name, str)
            or PurePosixPath(obsidian.relative(name)).name != name
            or not name.lower().endswith(".md")
            for name in names
        ) or len(set(names)) != len(names):
            raise ValueError
    except (ValueError, OSError, RsecError):
        raise RsecError("Invalid local review priority list") from None
    return names


def queue(conn):
    priority = priorities(conn)
    items = []
    overrides = {}
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name='raven_topics'").fetchone():
        overrides = {
            (row["path"], row["sha"]): row["topic"]
            for row in conn.execute("SELECT * FROM raven_topics")
        }
    for row in conn.execute("SELECT * FROM docs WHERE lower(path) LIKE '%.md' ORDER BY path"):
        name = PurePosixPath(row["path"]).name
        meta = json.loads(row["meta"])
        topic, authority, tags = taxonomy.suggest(name, meta.get("domain"))
        topic = overrides.get((row["path"], row["sha"]), topic)
        items.append(
            {
                "id": digest(row["path"]),
                "path": row["path"],
                "sha": row["sha"],
                "status": row["status"],
                "priority": priority.index(name) if name in priority else len(priority),
                "title": meta.get("title", name),
                "domain": topic,
                "authority": authority,
                "tags": tags,
                "origin": (
                    "Copia saneada"
                    if row["path"].startswith(DERIVED)
                    else meta.get("rights", {}).get("provenance", "Raven · procedencia pendiente")
                ),
                "meta": meta,
            }
        )
    return sorted(
        items,
        key=lambda item: (
            item["priority"],
            item["meta"].get("draft", False),
            not item["meta"].get("references"),
            item["path"],
        ),
    )


def related_notes(conn, path):
    return [
        {
            "path": row["path"],
            "title": PurePosixPath(row["path"]).stem,
            "id": digest(row["path"]),
            "status": row["status"],
        }
        for row in conn.execute(
            """SELECT d.path,d.status FROM docs d WHERE d.path<>? AND d.status IN ('REVIEW_REQUIRED','RAG_ELIGIBLE') AND d.path IN (
                  SELECT resolved FROM link_targets WHERE origin=?
                  UNION SELECT origin FROM link_targets WHERE resolved=?
                ) ORDER BY d.path LIMIT 24""",
            (path, path, path),
        )
    ]


def resolve_for_view(conn, path, kind, target):
    from urllib.parse import unquote, urlencode, urlsplit

    try:
        parsed = urlsplit(target)
    except ValueError:
        return None
    if parsed.scheme or parsed.netloc or "\\" in target or parsed.path.startswith("/"):
        return None
    normalized = unquote(parsed.path) if kind == "relative" else target
    row = conn.execute(
        """SELECT d.path FROM link_targets l JOIN docs d ON d.path=l.resolved
           WHERE l.origin=? AND l.kind=? AND l.target=? AND d.status IN ('REVIEW_REQUIRED','RAG_ELIGIBLE')""",
        (path, kind, normalized),
    ).fetchone()
    return (
        "/knowledge?" + urlencode({"tab": "review", "note": digest(row[0]), "view": "full"})
        if row
        else None
    )


def history(conn, path):
    return [
        dict(json.loads(row["event"]), event_id=row["event_id"])
        for row in conn.execute(
            "SELECT event_id,event FROM raven_actions WHERE path=? ORDER BY id DESC LIMIT 30",
            (path,),
        )
    ]


def last_event(conn, path):
    row = conn.execute(
        "SELECT event_id FROM raven_actions WHERE path=? ORDER BY id DESC LIMIT 1", (path,)
    ).fetchone()
    return row[0] if row else ""


def record_action(conn, vault, reviewers, reviewer_id, private_key, form):
    selected = next((item for item in queue(conn) if item["id"] == form.get("id")), None)
    if (
        not selected
        or selected["sha"] != form.get("sha")
        or last_event(conn, selected["path"]) != form.get("previous", "")
    ):
        raise RsecError("Review revision or decision changed. Reload the record")
    path, stamp = selected["path"], selected["sha"]
    action = form.get("action")
    comments = form.get("comments", "").strip()
    if (
        action
        not in {"permissions", "reject", "sanitize", "comment", "derivative", "classify", "revoke"}
        or not 5 <= len(comments) <= 1000
        or obsidian.screened(comments)
    ):
        raise RsecError("Provide one decision and a brief reason free of sensitive information")
    if not all(
        form.get(field, "no") in {"yes", "no"} for field in ("rag", "redistribution", "draft_rag")
    ):
        raise RsecError("Invalid permission")
    if set(form) - {
        "id",
        "sha",
        "previous",
        "action",
        "comments",
        "rag",
        "redistribution",
        "draft_rag",
        "provenance",
        "license",
        "derivative",
        "topic",
        "transforms",
    }:
        raise RsecError("Unexpected review fields")
    row = conn.execute("SELECT * FROM docs WHERE path=?", (path,)).fetchone()
    reviewer, key = reviewers.authority(reviewer_id, selected["authority"])
    if date.today() < reviewer.added_on:
        raise RsecError("Reviewer registration date is inconsistent")
    grant, raw, candidate = None, None, None
    topic = form.get("topic") if action == "classify" else None
    transforms = form.get("transforms", "").strip() if action == "derivative" else ""
    if len(transforms) > 400 or obsidian.screened(transforms):
        raise RsecError("Describe the transformation without sensitive values")
    if action == "classify" and topic not in taxonomy.TOPICS:
        raise RsecError("Choose a valid knowledge topic")
    if action == "permissions":
        rag, redistribute = form.get("rag") == "yes", form.get("redistribution") == "yes"
        if selected["status"] in {"QUARANTINED", "BLOCKED"}:
            raise RsecError("Quarantine requires an independently screened revision")
        draft_rag = bool(selected["meta"].get("draft")) and rag
        if draft_rag and form.get("draft_rag") != "yes":
            raise RsecError("Explicit private-only draft review is required")
        raw = read_review(conn, vault, row)
        origin = form.get("provenance", "").strip()
        license = form.get("license", "").strip()
        if (rag or redistribute) and (
            not origin
            or license.lower() in {"", "unknown", "unverified", "none", "desconocida", "pendiente"}
        ):
            raise RsecError("An affirmative permission needs source-specific provenance and rights")
        grant = index.Permission(
            path=path,
            sha256=stamp,
            provenance=origin or "operator withheld",
            license=license or "unknown",
            storage=rag,
            private_rag=rag,
            training=False,
            redistribution=redistribute,
            draft_rag=draft_rag,
        )
    elif action == "derivative":
        if selected["status"] != "QUARANTINED" or path.startswith(DERIVED):
            raise RsecError("Create a sanitized copy only from a quarantined original")
        read_review(conn, vault, row)
        text = form.get("derivative", "").strip()
        if not 35 <= len(text) <= 24000 or obsidian.screened(text):
            raise RsecError("The sanitized copy is empty, oversized or still triggers screening")
        raw = (text + "\n").encode("utf-8")
        candidate = DERIVED + digest([path, stamp, obsidian.sha(raw)]) + ".md"
        if conn.execute("SELECT 1 FROM docs WHERE path=?", (candidate,)).fetchone():
            raise RsecError("Sanitized revision already exists")
    event = {
        "policy": REVIEW_POLICY,
        "path": path,
        "sha256": stamp,
        "previous": last_event(conn, path),
        "domain": selected["authority"],
        "topic": topic,
        "transforms": transforms or None,
        "reviewer": reviewer.id,
        "action": action,
        "comments": comments,
        "rights": grant.model_dump() if grant else None,
        "candidate": candidate,
        "candidate_sha256": obsidian.sha(raw) if candidate else None,
        "at": datetime.now(UTC).isoformat(),
    }
    message = json.dumps(event, sort_keys=True, ensure_ascii=False).encode("utf-8")
    signed = sign_payload(message, private_key)
    verify_payload(message, signed, key)
    conn.execute(
        "INSERT INTO raven_actions(event_id,path,sha,event,signature,key_sha) VALUES(?,?,?,?,?,?)",
        (digest([event, signed]), path, stamp, json.dumps(event), signed, reviewer.key_sha256),
    )
    if action == "permissions":
        index.clear_note(conn, path)
        index.record(
            conn, path, stamp, index.permission_digest(grant, action), raw, grant, Counter()
        )
        if conn.execute("SELECT status FROM docs WHERE path=?", (path,)).fetchone()[0] != (
            "RAG_ELIGIBLE" if grant.private_rag else "REVIEW_REQUIRED"
        ):
            raise RsecError("Current note failed review screening")
        conn.execute(
            "INSERT OR REPLACE INTO raven_active VALUES(?,?,?,?)",
            (path, stamp, action, grant.model_dump_json()),
        )
    if action in {"reject", "sanitize", "revoke"}:
        conn.execute(
            "INSERT OR REPLACE INTO raven_active VALUES(?,?,?,NULL)", (path, stamp, action)
        )
        index.withhold_note(conn, path, action)
    if action == "classify":
        conn.execute("INSERT OR REPLACE INTO raven_topics VALUES(?,?,?)", (path, stamp, topic))
    if candidate:
        index.record(
            conn,
            candidate,
            obsidian.sha(raw),
            index.permission_digest(None, ""),
            raw,
            None,
            Counter(),
        )
        if (
            conn.execute("SELECT status FROM docs WHERE path=?", (candidate,)).fetchone()[0]
            != "REVIEW_REQUIRED"
        ):
            raise RsecError("Sanitized copy failed parser checks")
        conn.execute(
            "INSERT INTO raven_copies VALUES(?,?,?,?)", (candidate, path, stamp, decode(raw))
        )
    index.resolve_graph(conn, lambda: None)
    return digest(candidate) if candidate else selected["id"]
