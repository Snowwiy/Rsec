"""Pinned metadata inventory and a consultation-only skill router."""

import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field

from rsec.config import Strict
from rsec.errors import RsecError
from rsec.local_knowledge.index import match_text
from rsec.utils import bounded_read

CATALOG = Path("configs/knowledge_skills.json")
UPSTREAM = "https://github.com/mukul975/Anthropic-Cybersecurity-Skills"
REVISION = "54a798831d2266a3ca61ce68a7acb80b81160d57"
ID_PATTERN = r"^[a-z0-9][a-z0-9-]{0,99}$"
RISK = re.compile(
    r"exploit|red-team|penetration|evasion|persistence|exfiltration|credential-dump|phishing|malware-development"
)
SKILL = re.compile(r"^skills/([a-z0-9][a-z0-9-]{0,99})/SKILL\.md$")
SCHEMA = """
CREATE TABLE IF NOT EXISTS skills(
 id TEXT PRIMARY KEY, status TEXT NOT NULL, metadata TEXT NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS skill_fts USING fts5(
 id UNINDEXED, title, description, domain, tags, tokenize="unicode61 remove_diacritics 2"
);
"""


class Guide(Strict):
    use_when: str
    limitations: str
    avoid_when: str
    prerequisites: str
    procedure: str
    verification: str


class AuditedSkill(Strict):
    id: str = Field(pattern=ID_PATTERN)
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=15, max_length=550)
    domain: str = Field(pattern=ID_PATTERN)
    tags: list[str] = Field(min_length=1, max_length=15)
    license: str
    author: str
    version: str
    references: list[str] = Field(min_length=1, max_length=5)
    blob_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    git_blob_sha1: str | None = Field(default=None, pattern=r"^[a-f0-9]{40}$")
    consultation: bool
    rationale: str = Field(max_length=300)
    guide: Guide | None = None


def reviewed_catalog(path=CATALOG):
    try:
        raw = json.loads(bounded_read(path, 128 * 1024))
        if (
            set(raw) != {"version", "skills"}
            or raw["version"] != 1
            or not isinstance(raw["skills"], list)
        ):
            raise ValueError
        rows = [AuditedSkill.model_validate(item) for item in raw["skills"]]
        if len({x.id for x in rows}) != len(rows) or any(
            urlsplit(ref).scheme != "https" or not urlsplit(ref).hostname
            for item in rows
            for ref in item.references
        ):
            raise ValueError
    except (ValueError, TypeError, OSError, RsecError):
        raise RsecError("Invalid locally reviewed skills configuration") from None
    return rows


def load_tree(path):
    try:
        raw = json.loads(bounded_read(path, 7_000_000))
        if raw["sha"] != REVISION or raw["truncated"] is not False or len(raw["tree"]) > 25000:
            raise ValueError
        rows, scripts = {}, set()
        for item in raw["tree"]:
            name = item["path"]
            if match := SKILL.fullmatch(name):
                if item.get("mode") != "100644" or not re.fullmatch(r"[a-f0-9]{40}", item["sha"]):
                    raise ValueError
                if match[1] in rows:
                    raise ValueError
                rows[match[1]] = item["sha"]
            pieces = name.split("/", 3)
            if len(pieces) == 4 and pieces[0] == "skills" and pieces[2] == "scripts":
                scripts.add(pieces[1])
        if not rows:
            raise ValueError
    except (KeyError, TypeError, ValueError, OSError, RsecError):
        raise RsecError(
            "Tree must be a complete snapshot of the pinned skills repository"
        ) from None
    return rows, scripts


def tree_audit(path):
    rows, scripts = load_tree(path)
    tree = json.loads(bounded_read(path, 7_000_000))["tree"]
    folders = {name: set() for name in rows}
    for entry in tree:
        parts = entry["path"].split("/")
        if len(parts) >= 3 and parts[0] == "skills" and parts[1] in folders:
            folders[parts[1]].add("/".join(parts[2:]))
    slugs = Counter(
        re.sub(
            r"^(?:analyzing|implementing|performing|conducting|building|validating|auditing|detecting)-",
            "",
            key,
        )
        for key in rows
    )
    return {
        "inventoried": len(rows),
        "script_directories": len(scripts),
        "reference_directories": sum("references" in paths for paths in folders.values()),
        "per_skill_licenses": sum("LICENSE" in paths for paths in folders.values()),
        "identical_markdown_blobs": len(rows) - len(set(rows.values())),
        "matching_topic_clusters": sum(n > 1 for n in slugs.values()),
        "restricted_name_signals": sum(bool(RISK.search(name)) for name in rows),
    }


def refresh(conn, tree_path=None, catalog=CATALOG):
    reviewed = {row.id: row for row in reviewed_catalog(catalog)}
    rows, scripts = load_tree(tree_path) if tree_path else ({}, set())
    if tree_path and any(
        rows.get(audit.id) != audit.git_blob_sha1
        for audit in reviewed.values()
        if audit.blob_sha256 or audit.git_blob_sha1
    ):
        raise RsecError("Audited skill blob is missing or does not match its pinned review")
    conn.executescript(SCHEMA)
    with conn:
        conn.execute("DELETE FROM skill_fts")
        conn.execute("DELETE FROM skills")
        for item in sorted(rows.keys() | reviewed.keys()):
            provider = "community" if item in rows else "rsec"
            audit = reviewed.get(item)
            if audit and bool(audit.blob_sha256) != (provider == "community"):
                # The offline catalog keeps only locally authored entries until a tree is supplied.
                if provider == "rsec" and not tree_path:
                    continue
                raise RsecError("Skills audit does not match the configured source")
            status = "BLOCKED" if RISK.search(item) else "REVIEW_REQUIRED"
            risk = "restricted" if status == "BLOCKED" else "unassessed"
            metadata = {
                "id": item,
                "source": provider,
                "title": item.replace("-", " "),
                "description": "",
                "domain": "",
                "tags": [],
                "author": "",
                "version": "",
                "references": [],
                "license": "Apache-2.0 (repository)" if item in rows else "MIT",
                "scripts": item in scripts,
                "risk": risk,
                "dependencies": [],
                "dependency_status": "unreviewed",
                "git_blob_sha1": rows.get(item),
                "revision": REVISION if item in rows else audit.version,
                "source_url": f"{UPSTREAM}/blob/{REVISION}/skills/{item}/SKILL.md"
                if item in rows
                else "",
            }
            if audit:
                status = "CONSULTATION" if audit.consultation and status != "BLOCKED" else "BLOCKED"
                metadata.update(audit.model_dump())
                metadata["risk"] = "read_only" if status == "CONSULTATION" else "restricted"
                metadata["dependency_status"] = "none for local summary; upstream unapproved"
            conn.execute("INSERT INTO skills VALUES(?,?,?)", (item, status, json.dumps(metadata)))
            if status == "CONSULTATION":
                conn.execute(
                    "INSERT INTO skill_fts VALUES(?,?,?,?,?)",
                    (
                        item,
                        metadata["title"],
                        metadata["description"],
                        metadata["domain"],
                        " ".join(metadata["tags"]),
                    ),
                )
    return inventory(conn)


def inventory(conn):
    if (
        conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='skills'").fetchone()
        is None
    ):
        return {
            "community": 0,
            "reviewed": 0,
            "consultation": 0,
            "blocked": 0,
            "pending": 0,
            "execution": 0,
        }
    row = conn.execute(
        """SELECT count(CASE WHEN json_extract(metadata,'$.source')='community' THEN 1 END),
        count(CASE WHEN json_type(metadata,'$.rationale') IS NOT NULL THEN 1 END),
        count(CASE WHEN status='CONSULTATION' THEN 1 END),
        count(CASE WHEN status='BLOCKED' THEN 1 END),
        count(CASE WHEN status='REVIEW_REQUIRED' THEN 1 END) FROM skills"""
    ).fetchone()
    return dict(
        zip(("community", "reviewed", "consultation", "blocked", "pending"), row, strict=True)
    ) | {"execution": 0}


def library_counts(conn):
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='skills'").fetchone():
        return {}
    result = {}
    for source, total, checked, consult, blocked in conn.execute(
        """SELECT json_extract(metadata,'$.source'),count(*),
           sum(json_type(metadata,'$.rationale') IS NOT NULL),
           sum(status='CONSULTATION'),sum(status='BLOCKED')
           FROM skills GROUP BY 1"""
    ):
        result[source] = {
            "inventory": total,
            "scope_reviewed": checked,
            "consultation": consult,
            "blocked": blocked,
        }
    return result


def route(conn, query, *, domain="", source="", limit=5, budget=3600, relative_floor=0.0):
    expression = match_text(query)
    if not expression or not 1 <= limit <= 5 or inventory(conn)["consultation"] == 0:
        return []
    items = conn.execute(
        """SELECT s.metadata,-bm25(skill_fts,0,2,1,2,1.5) AS relevance FROM skill_fts f JOIN skills s ON f.id=s.id
        WHERE skill_fts MATCH ? AND s.status='CONSULTATION' AND (?='' OR f.domain=?)
          AND (?='' OR json_extract(s.metadata,'$.source')=?)
        ORDER BY relevance DESC,s.id LIMIT ?""",
        (expression, domain, domain, source, source, limit),
    )
    result = []
    best = None
    for raw, relevance in items:
        if best is None:
            best = relevance
        if relevance < best * relative_floor:
            break
        item = json.loads(raw)
        hit = {
            key: item[key]
            for key in (
                "id",
                "title",
                "description",
                "domain",
                "source",
                "source_url",
                "references",
                "license",
                "revision",
            )
        }
        hit["selection"] = "BM25 sobre título, resumen revisado, dominio y etiquetas"
        hit["execution_allowed"] = False
        if item.get("guide"):
            hit["guide"] = item["guide"]
        length = len(json.dumps(hit, ensure_ascii=False))
        if length <= budget:
            result.append(hit)
            budget -= length
    return result
