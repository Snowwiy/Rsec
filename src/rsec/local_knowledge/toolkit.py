"""Static-only inspection of local Python candidates. Imports are never run."""

import ast
import json
import re
from pathlib import PurePosixPath
from typing import Literal

from pydantic import Field

from rsec.config import Strict

RISK_GROUPS = {
    "network": {"socket", "ssl", "requests", "httpx", "urllib", "aiohttp", "boto3", "paramiko"},
    "subprocess": {"subprocess", "pty", "commands", "os.system", "os.popen", "os.spawn"},
    "files": {"open", "pathlib", "shutil", "os.open", "os.scandir", "os.listdir"},
    "writes": {"write", "write_bytes", "write_text", "rename", "replace", "mkdir", "makedirs"},
    "deletion": {"unlink", "remove", "rmdir", "rmtree"},
    "credentials": {"keyring", "getpass", "os.environ", "os.getenv", "dotenv"},
    "dynamic_or_serialization": {
        "eval",
        "exec",
        "compile",
        "pickle",
        "marshal",
        "importlib",
        "yaml.load",
        "__import__",
    },
    "privilege": {"ctypes", "setuid", "setgid", "chmod", "chown", "sudo"},
}
REVIEW_RISK = {
    "network",
    "subprocess",
    "deletion",
    "credentials",
    "dynamic_or_serialization",
    "privilege",
    "writes",
}
FOCUS = {
    "Integridad y evidencias": r"hash|manifest|evidence|integrity",
    "Telemetría y detecciones": r"log|telemetry|event|detect",
    "Casos e informes": r"case|report",
    "Esquemas": r"schema|normaliz|validat",
}


def candidates(conn):
    items = []
    for path, sha, data in conn.execute(
        "SELECT path,sha,meta FROM docs WHERE status='TOOL_CANDIDATE' ORDER BY path"
    ):
        item = json.loads(data)
        if item.get("syntax") != "parsed" or item.get("kind") in {"test", "fixture"}:
            continue
        filename = PurePosixPath(path).name
        focus = next(
            (label for label, pattern in FOCUS.items() if re.search(pattern, filename, re.I)), ""
        )
        items.append(
            {
                **item,
                "name": filename,
                "path": path,
                "sha": sha,
                "focus": focus,
                "review_first": bool(focus) and not REVIEW_RISK.intersection(item["flags"]),
            }
        )
    return sorted(
        items, key=lambda item: (not item["review_first"], len(item["flags"]), item["name"])
    )


class ToolLimits(Strict):
    timeout_seconds: int = Field(ge=1, le=30)
    memory_mib: int = Field(ge=8, le=256)
    output_bytes: int = Field(ge=1, le=65536)


class ToolDefinition(Strict):
    """Future registration metadata only. This version has no execution backend."""

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,99}$")
    description: str = Field(min_length=8, max_length=500)
    input_schema: dict
    output_schema: dict
    permissions: list[Literal["fixture_read", "sandbox_write"]]
    limits: ToolLimits
    resources: list[str]
    side_effects: list[str]
    dependencies: list[str]
    provenance: str
    audit_status: Literal["REVIEW_REQUIRED", "BLOCKED"] = "REVIEW_REQUIRED"


def qualified(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts))


def audit(path, text):
    name = PurePosixPath(path).name
    kind = (
        "test"
        if name.startswith("test_") or name.endswith("_test.py")
        else "fixture"
        if name == "conftest.py" or "fixtures" in PurePosixPath(path).parts
        else "module"
    )
    result = {"kind": kind, "status": "REVIEW_REQUIRED", "lines": len(text.splitlines())}
    try:
        parsed = ast.parse(text)
    except (SyntaxError, RecursionError, ValueError):
        return {**result, "syntax": "invalid", "imports": [], "flags": []}
    imports, aliases, names = set(), {}, set()
    errors = False
    for node in ast.walk(parsed):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            prefix = (node.module or "") + "." if isinstance(node, ast.ImportFrom) else ""
            for item in node.names:
                imported = (prefix + item.name).strip(".")
                imports.add(imported)
                aliases[item.asname or item.name.split(".")[0]] = (
                    imported if prefix or item.asname else item.name.split(".")[0]
                )
        if isinstance(node, (ast.Call, ast.Attribute)):
            raw = qualified(node.func if isinstance(node, ast.Call) else node)
            anchor, _, tail = raw.partition(".")
            expanded = aliases.get(anchor, anchor)
            names.update((raw, expanded + ("." + tail if tail else ""), raw.rsplit(".", 1)[-1]))
        if isinstance(node, ast.Try):
            errors = True
        if (
            kind == "module"
            and isinstance(node, ast.If)
            and isinstance(node.test, ast.Compare)
            and isinstance(node.test.left, ast.Name)
            and node.test.left.id == "__name__"
            and any(
                isinstance(value, ast.Constant) and value.value == "__main__"
                for value in node.test.comparators
            )
        ):
            result["kind"] = "script"
    names.update(imports)
    flags = [
        group
        for group, matches in RISK_GROUPS.items()
        if any(name == term or name.startswith(term + ".") for name in names for term in matches)
    ]
    return {
        **result,
        "syntax": "parsed",
        "imports": sorted(imports)[:80],
        "flags": flags,
        "handles_exceptions": errors,
    }
