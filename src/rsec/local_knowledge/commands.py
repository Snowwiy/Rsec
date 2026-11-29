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
    choices.add_parser("rights-draft", help="Create a private, unapproved per-note manifest")
    find = choices.add_parser("search", help="Find approved local context, including private text")
    find.add_argument("query")
    for field in ("domain", "source", "tag", "license"):
        find.add_argument("--" + field, default="")
    catalog = choices.add_parser("skills-refresh", help="Index metadata from the pinned Git tree")
    catalog.add_argument("--tree", type=Path)
    router = choices.add_parser("route", help="Select eligible consultation cards")
    router.add_argument("query")
    router.add_argument("--domain", default="")
    router.add_argument("--limit", type=int, default=5)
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
    if args.action == "mcp":
        from rsec.local_knowledge.mcp import serve

        serve(private_context=args.private_context)
        return None
    with index.connect(index.DEFAULT_DB) as conn:
        if args.action == "status":
            return index.dashboard(conn) | {"skills": skills.inventory(conn)}
        if args.action == "rights-draft":
            return rights_draft(conn)
        if args.action == "route":
            return {"results": skills.route(conn, args.query, domain=args.domain, limit=args.limit)}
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
