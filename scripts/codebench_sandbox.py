"""Evaluate the public Python CodeBench cases inside an explicit Linux sandbox."""

import argparse
import contextlib
import json
import os
import resource
import signal
import subprocess
import tempfile
from pathlib import Path

from rsec.data import load_rows
from rsec.datasets.evidence import Prediction, score_codebench
from rsec.datasets.software import CODEBENCH, load_codebench
from rsec.utils import digest, jsonl, sha256

ISOLATED_LIMITS = """
import resource
resource.setrlimit(resource.RLIMIT_NPROC, (32, 32))
"""
BOUNDARY = """
import os, resource
assert os.geteuid() == 65534
assert "RSEC_SANDBOX_CANARY" not in os.environ
for path in ("/home", "/mnt/g", "/run/docker.sock", "/sys", "/init"):
    assert not os.path.exists(path)
assert len(open("/proc/net/route").read().splitlines()) == 1
assert os.statvfs("/tmp").f_blocks * os.statvfs("/tmp").f_frsize <= 8 * 1024**2
assert resource.getrlimit(resource.RLIMIT_AS)[0] == 192 * 1024**2
assert resource.getrlimit(resource.RLIMIT_CPU)[0] == 2
assert resource.getrlimit(resource.RLIMIT_NPROC) == (32, 32)
print("boundary verified")
"""
RUNNER = """
import json, runpy
with open("/task.json") as file:
    task = json.load(file)
fn = runpy.run_path("/solution.py")[task["function"]]
args = task["args"]
mode = task["mode"]
if mode == "invalid":
    touched = []
    def source():
        touched.append(True)
        yield 1
    try:
        list(fn(source(), args[0]))
    except ValueError:
        result = not touched
    else:
        result = False
elif mode == "batch":
    result = list(fn(iter(args[0]), args[1]))
else:
    result = fn(*args)
    if mode == "items":
        result = list(result.items())
    elif mode == "unchanged":
        result = args
print(json.dumps(result, allow_nan=False))
"""

# Public checks. Inputs and expectations remain outside the submission's file.
CHECKS = {
    "codebench-coalesce": (
        "coalesce",
        {
            "empty": ([[]], [], "value"),
            "touching": ([[[5, 6], [1, 3], [3, 5]]], [[1, 6]], "value"),
            "nested": ([[[1, 7], [2, 4], [8, 8]]], [[1, 7]], "value"),
            "input_unchanged": ([[[3, 5], [1, 3]]], [[[3, 5], [1, 3]]], "unchanged"),
        },
    ),
    "codebench-pagination": (
        "page",
        {
            "first_page": ([[1, 4, 6], None, 2], [[1, 4], 4], "value"),
            "past_end": ([[1, 4, 6], 7, 2], [[], None], "value"),
            "exclusive_cursor": ([[1, 4, 6, 9], 4, 1], [[6], 6], "value"),
            "exact_page": ([[1, 4, 6], 4, 1], [[6], None], "value"),
        },
    ),
    "codebench-batch": (
        "batches",
        {
            "generator": ([[3, 1, 4, 2], 2], [[3, 1], [4, 2]], "batch"),
            "partial": ([[1, 2, 3], 2], [[1, 2], [3]], "batch"),
            "empty": ([[], 1], [], "batch"),
            "invalid_size": ([0], True, "invalid"),
        },
    ),
    "codebench-journal": (
        "project",
        {
            "signed": ([[["b", -4], ["b", 1], ["a", 2]]], [["a", 2], ["b", -3]], "items"),
            "zero_balance": ([[["x", 2], ["x", -2]]], [["x", 0]], "items"),
            "deterministic": ([[["z", 1], ["a", 2]]], [["a", 2], ["z", 1]], "items"),
            "no_mutation": ([[["z", 1], ["a", 2]]], [[["z", 1], ["a", 2]]], "unchanged"),
        },
    ),
}


def constrain():
    for kind, limit in (
        (resource.RLIMIT_AS, 192 * 1024**2),
        (resource.RLIMIT_CPU, 2),
        (resource.RLIMIT_FSIZE, 256 * 1024),
        (resource.RLIMIT_NOFILE, 48),
        (resource.RLIMIT_CORE, 0),
    ):
        resource.setrlimit(kind, (limit, limit))


def sandbox(binary, script, files=()):
    argv = [
        str(binary),
        "--unshare-all",
        "--unshare-user",
        "--disable-userns",
        "--uid",
        "65534",
        "--gid",
        "65534",
        "--cap-drop",
        "ALL",
        "--new-session",
        "--die-with-parent",
        "--clearenv",
        "--setenv",
        "PATH",
        "/usr/bin",
        "--setenv",
        "HOME",
        "/tmp",
        "--ro-bind",
        "/usr",
        "/usr",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib64",
        "/lib64",
        "--proc",
        "/proc",
        "--remount-ro",
        "/proc",
        "--dev",
        "/dev",
        "--size",
        str(8 * 1024**2),
        "--tmpfs",
        "/tmp",
        "--chdir",
        "/tmp",
    ]
    for file, mount in files:
        argv.extend(["--ro-bind", str(file), mount])
    argv.extend(["/usr/bin/python3", "-I", "-S", "-B", "-c", ISOLATED_LIMITS + script])
    with tempfile.TemporaryFile() as output:
        with subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=output,
            start_new_session=True,
            preexec_fn=constrain,  # exact Linux fixture limits
            env={**os.environ, "RSEC_SANDBOX_CANARY": "present-outside"},
        ) as job:
            try:
                job.wait(timeout=5)
            except subprocess.TimeoutExpired:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(job.pid, signal.SIGKILL)
                job.wait()
        output.seek(0)
        return job.returncode, output.read(256 * 1024)


def verify(binary):
    code, output = sandbox(binary, BOUNDARY)
    if code != 0 or output.strip() != b"boundary verified":
        raise RuntimeError(
            f"Sandbox preflight failed ({code}): {output[:500].decode(errors='replace')}"
        )


def evaluate(binary, predictions, output):
    verify(binary)
    output.mkdir(exist_ok=False)
    cases = {case.id: case for case in load_codebench(CODEBENCH)}
    harness = digest([sha256(Path(__file__)), sha256(binary)])
    records = []
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        solution, task = root / "solution.py", root / "task.json"
        for raw in load_rows(predictions):
            pred = Prediction.model_validate(raw)
            case = cases[pred.case_id]
            if not case.unit_checks:
                continue
            function, checks = CHECKS[case.family]
            try:
                source = json.loads(json.loads(pred.response))["code"]
            except (TypeError, KeyError, ValueError):
                source = ""
            if not isinstance(source, str) or len(source.encode()) > 24_000:
                source = ""
            solution.write_text(source, encoding="utf-8")
            results = {}
            for check, (args, expected, mode) in checks.items():
                task.write_text(json.dumps({"function": function, "args": args, "mode": mode}))
                code, observed = sandbox(
                    binary,
                    RUNNER,
                    (
                        (solution, "/solution.py"),
                        (task, "/task.json"),
                    ),
                )
                try:
                    results[check] = code == 0 and json.loads(observed) == expected
                except (ValueError, UnicodeError):
                    results[check] = False
            records.append(
                {
                    "prediction_sha256": pred.fingerprint(),
                    "harness_sha256": harness,
                    "results": results,
                }
            )
    unit = output / "unit-evidence.jsonl"
    jsonl(unit, records)
    return score_codebench(
        CODEBENCH, [predictions], unit, harness, [1, 2, 5], output / "score.json"
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bubblewrap", type=Path)
    cli.add_argument("--predictions", type=Path)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    if bool(args.predictions) != bool(args.output):
        cli.error("Specify predictions and output together")
    if args.predictions:
        print(
            json.dumps(evaluate(args.bubblewrap.resolve(), args.predictions, args.output), indent=2)
        )
    else:
        verify(args.bubblewrap.resolve())
        print("CodeBench isolation verified")


if __name__ == "__main__":
    main()
