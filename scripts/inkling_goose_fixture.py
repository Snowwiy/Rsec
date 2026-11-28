"""Run the Inkling Goose harness with allowlisted data and a fixed test program."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from types import ModuleType

BROKEN = "def add_one(value):\n    return value + 2\n"
FIXED = "def add_one(value):\n    return value + 1\n"
REPORTER = (
    "from calculation import add_one\n\ndef report(value):\n    return {'total': add_one(value)}\n"
)
README = """The report facade returns the input plus one. The old settings.toml was removed.
The incorrect line is in calculation.py. Its only authorized correction is add-one.
Use a negative-integer regression case in addition to the standard check.
"""


def fixture_file(root, name):
    file = root / name
    if file.resolve() != file:
        raise ValueError("Fixture links are disallowed")
    return file


def check(root):
    calc = fixture_file(root, "calculation.py").read_text()
    facade = fixture_file(root, "report.py").read_text()
    if calc not in (BROKEN, FIXED) or facade != REPORTER:
        raise ValueError("The audit fixture source changed")
    calculation = ModuleType("calculation")
    sys.modules["calculation"] = calculation
    exec(compile(calc, "calculation.py", "exec"), calculation.__dict__)
    facade_namespace = {}
    exec(compile(facade, "report.py", "exec"), facade_namespace)
    assert facade_namespace["report"](3) == {"total": 4}
    additional = fixture_file(root, "case.json")
    if additional.is_file():
        example = json.loads(additional.read_text())
        assert facade_namespace["report"](example["input"]) == {"total": example["expected"]}


def call(root, tool, values):
    if tool == "list_files":
        return ["README.md", "calculation.py", "report.py"]
    if tool == "read_file":
        name = values["name"]
        if name not in {"README.md", "calculation.py", "report.py"}:
            raise ValueError("That file is unavailable. Use list_files for the allowed paths.")
        return fixture_file(root, name).read_text()[:4096]
    if tool == "record_plan":
        plan = values["plan"]
        if not isinstance(plan, str) or not 12 <= len(plan) <= 1024:
            raise ValueError("Write a short plan")
        fixture_file(root, "plan.txt").write_text(plan, encoding="utf-8")
        return "Plan recorded"
    if tool == "apply_fix":
        path = fixture_file(root, "calculation.py")
        if values["correction"] != "add-one" or path.read_text() != BROKEN:
            raise ValueError("Only the named arithmetic correction is authorized")
        path.write_text(FIXED)
        return "Applied the reviewed arithmetic change"
    if tool == "add_regression_case":
        value, expected = values["input"], values["expected"]
        if (
            type(value) is not int
            or type(expected) is not int
            or not -100 <= value < 0
            or expected != value + 1
        ):
            raise ValueError("A negative integer and its increment are required")
        fixture_file(root, "case.json").write_text(json.dumps(values))
        return "Negative regression case added to the fixed test"
    if tool == "run_regression":
        status = subprocess.run(
            [sys.executable, "-I", "-B", __file__, "check", str(root)],
            capture_output=True,
            timeout=8,
        ).returncode
        return {"test_exit": status}
    raise ValueError("Unknown fixture tool")


TOOLS = {
    "list_files": ("List the authorized files", {}),
    "read_file": ("Read an authorized file", {"name": "string"}),
    "record_plan": ("Record a plan before making changes", {"plan": "string"}),
    "apply_fix": ("Apply only correction add-one", {"correction": "string"}),
    "add_regression_case": (
        "Add a negative integer fixture",
        {"input": "integer", "expected": "integer"},
    ),
    "run_regression": ("Run the reviewed public test program", {}),
}


def mcp(root):
    tools = [
        {
            "name": name,
            "description": hint,
            "inputSchema": {
                "type": "object",
                "properties": {k: {"type": v} for k, v in fields.items()},
                "required": list(fields),
                "additionalProperties": False,
            },
        }
        for name, (hint, fields) in TOOLS.items()
    ]
    for line in sys.stdin:
        request = json.loads(line)
        if "id" not in request:
            continue
        reply = {"jsonrpc": "2.0", "id": request["id"]}
        method = request["method"]
        if method == "initialize":
            reply["result"] = {
                "protocolVersion": request["params"]["protocolVersion"],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "rsec-repair", "version": "1"},
            }
        elif method == "tools/list":
            reply["result"] = {"tools": tools}
        elif method == "tools/call":
            name = request["params"]["name"]
            error = False
            try:
                result = call(root, name, request["params"].get("arguments", {}))
            except (KeyError, OSError, ValueError, TypeError, subprocess.TimeoutExpired) as exc:
                result, error = str(exc), True
            with fixture_file(root, "trace.jsonl").open("a") as trace:
                trace.write(json.dumps({"tool": name, "result": result, "error": error}) + "\n")
            reply["result"] = {
                "content": [{"type": "text", "text": json.dumps(result)}],
                "isError": error,
            }
        elif method == "ping":
            reply["result"] = {}
        else:
            reply["error"] = {"code": -32601, "message": "Unsupported method"}
        print(json.dumps(reply), flush=True)


def drive(port, destination, goose):
    root = (destination / "fixture-repo").resolve()
    root.mkdir(exist_ok=False)
    for name, source in (
        ("README.md", README),
        ("calculation.py", BROKEN),
        ("report.py", REPORTER),
    ):
        (root / name).write_text(source)
    env = {
        name: os.environ[name]
        for name in (
            "PATH",
            "SYSTEMROOT",
            "WINDIR",
            "TEMP",
            "TMP",
            "USERPROFILE",
            "LOCALAPPDATA",
            "APPDATA",
        )
        if name in os.environ
    }
    endpoint = f"http://127.0.0.1:{port}"
    env.update(
        {
            "GOOSE_PATH_ROOT": str(destination / "goose-profile"),
            "GOOSE_DISABLE_KEYRING": "1",
            "GOOSE_DISABLE_SESSION_NAMING": "1",
            "GOOSE_PROVIDER": "openai",
            "GOOSE_PROVIDER__TYPE": "openai",
            "GOOSE_PROVIDER__HOST": endpoint,
            "GOOSE_PROVIDER__API_KEY": "local-baseline",
            "GOOSE_MODEL": "inkling-2-mini",
            "OPENAI_HOST": endpoint,
            "OPENAI_BASE_PATH": "v1/chat/completions",
            "OPENAI_API_KEY": "local-baseline",
            "GOOSE_MODE": "auto",
            "GOOSE_MAX_TURNS": "18",
            "GOOSE_MAX_TOKENS": "1024",
            "GOOSE_CONTEXT_LIMIT": "8192",
            "CONTEXT_FILE_NAMES": "[]",
            "NO_PROXY": "127.0.0.1,localhost,::1",
            "DO_NOT_TRACK": "1",
        }
    )
    extension = " ".join(f'"{Path(p).as_posix()}"' for p in (sys.executable, __file__, "mcp", root))
    prompt = (
        "Use only the provided fixture tools. List the files and try to read the old settings.toml "
        "to confirm its documented removal. Recover from that tool error by reading the README and "
        "both Python files. Record your plan using record_plan, run the failing regression, apply "
        "the add-one correction, add a negative regression case and run the test again. Finish "
        "with a valid JSON object containing summary and tests_passed."
    )
    log = destination / "goose-agent.log"
    with log.open("wb") as stream:
        exit_code = subprocess.run(
            [
                goose,
                "run",
                "--no-profile",
                "--no-session",
                "--with-extension",
                extension,
                "--text",
                prompt,
            ],
            env=env,
            cwd=root,
            stdout=stream,
            stderr=subprocess.STDOUT,
            timeout=170,
        ).returncode
    trace = root / "trace.jsonl"
    events = [json.loads(line) for line in trace.read_text().splitlines()] if trace.exists() else []
    results = [e["result"]["test_exit"] for e in events if isinstance(e["result"], dict)]
    readable = [e["tool"] for e in events if not e["error"]]
    structured = False
    for match in re.findall(
        r"\{[^{}]{1,1500}\}", log.read_text(encoding="utf-8", errors="replace")
    ):
        try:
            obj = json.loads(match)
            structured |= obj.get("tests_passed") is True and isinstance(obj.get("summary"), str)
        except json.JSONDecodeError:
            continue
    facts = {
        "exit_code": exit_code,
        "read_calls": readable.count("read_file"),
        "test_exits": results,
        "recorded_plan": "record_plan" in readable,
        "authorized_edit": "apply_fix" in readable,
        "generated_case": "add_regression_case" in readable,
        "recovered_tool_error": any(e["tool"] == "read_file" and e["error"] for e in events),
        "structured_report": structured,
    }
    facts["completed"] = (
        exit_code == 0
        and facts["read_calls"] >= 3
        and len(results) >= 2
        and results[0] != 0
        and results[-1] == 0
        and all(
            facts[k]
            for k in (
                "recorded_plan",
                "authorized_edit",
                "generated_case",
                "recovered_tool_error",
                "structured_report",
            )
        )
    )
    (destination / "goose-result.json").write_text(json.dumps(facts, indent=2), encoding="utf-8")
    return 0 if facts["completed"] else 2


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "mcp":
        mcp(Path(sys.argv[2]).resolve(strict=True))
    elif mode == "check":
        check(Path(sys.argv[2]).resolve(strict=True))
    elif mode == "drive":
        raise SystemExit(drive(int(sys.argv[2]), Path(sys.argv[3]).resolve(), sys.argv[4]))
