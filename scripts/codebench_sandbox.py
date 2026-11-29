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
from rsec.utils import digest, jsonl, sha256, write_json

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
COMPILE = """
with open("/solution.py", "rb") as file:
    compile(file.read(), "/solution.py", "exec", dont_inherit=True)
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


def evaluate(binary, predictions, output, capture=None):
    verify(binary)
    output.mkdir(exist_ok=False)
    cases = {case.id: case for case in load_codebench(CODEBENCH)}
    harness = digest([sha256(Path(__file__)), sha256(binary)])
    records = []
    captures = list(load_rows(capture)) if capture else []
    capture_by_id = {row["id"]: row for row in captures}
    if capture and (len(captures) != len(capture_by_id) or set(capture_by_id) != set(cases)):
        raise ValueError("Capture must bind exactly one response for each CodeBench case")
    counts = dict.fromkeys(
        (
            "truncated",
            "complete",
            "complete_incorrect",
            "format_errors",
            "compilation_errors",
            "functional_errors",
        ),
        0,
    )
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        solution, task = root / "solution.py", root / "task.json"
        for raw in load_rows(predictions):
            pred = Prediction.model_validate(raw)
            if pred.conditions.inference.get("budgeted_code") and not capture:
                raise ValueError(
                    "Measured-budget CodeBench requires original capture and stop evidence"
                )
            case = cases[pred.case_id]
            if not case.unit_checks:
                continue
            function, checks = CHECKS[case.family]
            response = json.loads(pred.response)
            try:
                source = json.loads(response)["code"]
            except (TypeError, KeyError, ValueError):
                source = None
            ended_by_limit = False
            if capture:
                proof = capture_by_id[case.id]
                if (
                    proof["response"] != response
                    or proof["response_sha256"] != digest(response)
                    or proof["case_sha256"] != pred.case_sha256
                ):
                    raise ValueError("Generation capture and bound prediction differ")
                ended_by_limit = proof.get("finish") == "length"
            results = dict.fromkeys(checks, False)
            if ended_by_limit:
                counts["truncated"] += 1
            elif not isinstance(source, str) or not source.strip() or len(source.encode()) > 24_000:
                counts["format_errors"] += 1
            else:
                counts["complete"] += 1
                solution.write_text(source, encoding="utf-8")
                compile_code, _ = sandbox(binary, COMPILE, ((solution, "/solution.py"),))
                if compile_code:
                    counts["compilation_errors"] += 1
                    counts["complete_incorrect"] += 1
                else:
                    for check, (args, expected, mode) in checks.items():
                        task.write_text(
                            json.dumps({"function": function, "args": args, "mode": mode})
                        )
                        code, observed = sandbox(
                            binary, RUNNER, ((solution, "/solution.py"), (task, "/task.json"))
                        )
                        try:
                            results[check] = code == 0 and json.loads(observed) == expected
                        except (ValueError, UnicodeError):
                            pass
                    if not all(results.values()):
                        counts["functional_errors"] += 1
                        counts["complete_incorrect"] += 1
            records.append(
                {
                    "prediction_sha256": pred.fingerprint(),
                    "harness_sha256": harness,
                    "results": results,
                }
            )
    unit = output / "unit-evidence.jsonl"
    jsonl(unit, records)
    score = score_codebench(
        CODEBENCH, [predictions], unit, harness, [1, 2, 5], output / "score.json"
    )
    if capture:
        total = counts["complete"]
        counts["pass_at_1_complete"] = (
            (total - counts["complete_incorrect"]) / total if total else None
        )
        write_json(output / "completion.json", {**counts, "capture_sha256": sha256(capture)})
        return {**score, "completion": counts}
    return score


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bubblewrap", type=Path)
    cli.add_argument("--predictions", type=Path)
    cli.add_argument("--output", type=Path)
    cli.add_argument(
        "--capture", type=Path, help="Raw completion evidence bound to the predictions"
    )
    args = cli.parse_args()
    if bool(args.predictions) != bool(args.output) or (args.capture and not args.predictions):
        cli.error("Specify predictions and output together")
    if args.predictions:
        print(
            json.dumps(
                evaluate(args.bubblewrap.resolve(), args.predictions, args.output, args.capture),
                indent=2,
            )
        )
    else:
        verify(args.bubblewrap.resolve())
        print("CodeBench isolation verified")


if __name__ == "__main__":
    main()
