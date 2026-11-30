"""Workspace entry points for the local knowledge components."""

import json
from pathlib import Path

from rsec.datasets.reviewer_setup import restrict
from rsec.errors import RsecError
from rsec.local_knowledge import index, obsidian, skills
from rsec.utils import write_json


def add_commands(commands):
    cmd = commands.add_parser("knowledge", help="Offline Raven inventory and skills search")
    choices = cmd.add_subparsers(dest="action", required=True)
    sync = choices.add_parser("sync", help="Read the authorized vault; update the private index")
    sync.add_argument("source", type=Path)
    sync.add_argument("--rights", type=Path)
    choices.add_parser("status", help="Return sanitized counts")
    workstation = choices.add_parser(
        "workstation", help="Resolve the authorized local vault for the launcher"
    )
    workstation.add_argument("--remember-vault", type=Path)
    choices.add_parser("rights-draft", help="Create a private, unapproved per-note manifest")
    quarantine = choices.add_parser(
        "quarantine-audit", help="Audit quarantined notes without printing any text"
    )
    quarantine.add_argument("source", type=Path)
    audit = choices.add_parser(
        "local-audit", help="Build private dossier metadata without exporting source text"
    )
    audit.add_argument("source", type=Path)
    find = choices.add_parser("search", help="Find approved local context, including private text")
    find.add_argument("query")
    for field in ("domain", "source", "tag", "license"):
        find.add_argument("--" + field, default="")
    catalog = choices.add_parser("skills-refresh", help="Index metadata from the pinned Git tree")
    catalog.add_argument("--tree", type=Path)
    skill_audit = choices.add_parser(
        "skills-audit", help="Audit the complete pinned tree without reading scripts"
    )
    skill_audit.add_argument("tree", type=Path)
    router = choices.add_parser("route", help="Select eligible consultation cards")
    router.add_argument("query")
    router.add_argument("--domain", default="")
    router.add_argument("--limit", type=int, default=5)
    context = choices.add_parser(
        "context", help="Route approved cards and optionally private excerpts"
    )
    context.add_argument("query")
    context.add_argument("--budget", type=int, default=6000)
    context.add_argument("--limit", type=int, default=3)
    context.add_argument("--private-context", action="store_true")
    mcp = choices.add_parser("mcp", help="Read-only stdio extension for an isolated local client")
    mcp.add_argument("--private-context", action="store_true")


def prepare_root():
    directory = index.private_root(index.DEFAULT_DB.absolute()).parent
    if not directory.exists():
        directory.mkdir(parents=True, mode=0o700)
        restrict(directory)
    return directory


def rights_draft(conn):
    path = index.DEFAULT_DB.parent / "rights-draft.json"
    rights = []
    for row in conn.execute(
        "SELECT path,sha,meta FROM docs WHERE status='REVIEW_REQUIRED' ORDER BY path"
    ):
        meta = json.loads(row["meta"])
        if meta["draft"]:
            continue
        rights.append(
            {
                "path": row["path"],
                "sha256": row["sha"],
                "provenance": "review pending",
                "license": "unknown",
                "storage": False,
                "private_rag": False,
                "training": False,
                "redistribution": False,
            }
        )
    try:
        write_json(path, {"version": 1, "notes": rights})
    except FileExistsError:
        raise RsecError(
            "The private rights draft already exists; preserve the prior review"
        ) from None
    return {"draft_records": len(rights), "path": str(path)}


def dispatch(args):
    if args.action == "workstation":
        from base64 import b64encode

        from rsec.local_knowledge.session import remember_vault, remembered_vault

        if args.remember_vault:
            remember_vault(args.remember_vault)
        return {"vault_utf8": b64encode(str(remembered_vault()).encode()).decode("ascii")}
    if args.action == "sync":
        source = obsidian.local_path(args.source)
        if index.DEFAULT_DB.absolute().is_relative_to(source):
            raise RsecError("Use a separate private index directory")
        prepare_root()
        return index.synchronize(source, args.rights, index.DEFAULT_DB)
    if args.action == "skills-refresh":
        prepare_root()
        with index.connect(index.DEFAULT_DB, write=True) as conn:
            return skills.refresh(conn, args.tree)
    if args.action == "skills-audit":
        return skills.tree_audit(args.tree)
    if args.action == "mcp":
        from rsec.local_knowledge.mcp import local_provider, serve

        serve(private_context=args.private_context and local_provider())
        return None
    if args.action == "quarantine-audit":
        from rsec.local_knowledge.review import quarantine_audit

        with index.connect(index.DEFAULT_DB) as conn:
            rows, summary = quarantine_audit(conn, args.source)
        write_json(index.DEFAULT_DB.parent / "quarantine-audit.json", rows, overwrite=True)
        return {"audited": len(rows), **summary}
    if args.action == "local-audit":
        from rsec.local_knowledge.local_audit import write_reports

        return write_reports(args.source)
    with index.connect(index.DEFAULT_DB) as conn:
        if args.action == "status":
            return index.dashboard(conn) | {"skills": skills.inventory(conn)}
        if args.action == "rights-draft":
            return rights_draft(conn)
        if args.action == "route":
            return {"results": skills.route(conn, args.query, domain=args.domain, limit=args.limit)}
        if args.action == "context":
            from rsec.local_knowledge.routing import select

            return select(
                conn, args.query, budget=args.budget, limit=args.limit, private=args.private_context
            )
        return {
            "results": index.search(
                conn,
                args.query,
                domain=args.domain,
                source=args.source,
                tag=args.tag,
                license=args.license,
            )
        }
