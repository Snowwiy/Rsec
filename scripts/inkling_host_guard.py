"""Measure and bound host memory around a single Windows-to-WSL validation."""

import argparse
import ctypes
import json
import subprocess
import time
from pathlib import Path

MIB = 1024**2
INKLING_COMMIT_BUDGET_MIB = 21 * 1024


class Performance(ctypes.Structure):
    _fields_ = (
        [("size", ctypes.c_ulong)]
        + [
            (key, ctypes.c_size_t)
            for key in (
                "commit",
                "limit",
                "peak",
                "ram",
                "available",
                "cache",
                "kernel",
                "paged",
                "nonpaged",
                "page_size",
            )
        ]
        + [(key, ctypes.c_ulong) for key in ("handles", "processes", "threads")]
    )


class PageFile(ctypes.Structure):
    _fields_ = [
        ("size", ctypes.c_ulong),
        ("reserved", ctypes.c_ulong),
        ("total", ctypes.c_size_t),
        ("used", ctypes.c_size_t),
        ("peak", ctypes.c_size_t),
    ]


def pagefile_usage(page_size):
    files = []
    callback = ctypes.WINFUNCTYPE(
        ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(PageFile), ctypes.c_wchar_p
    )

    @callback
    def receive(_, info, _filename):
        files.append(info.contents.used)
        return 1

    try:
        enumerate_files = ctypes.windll.psapi.EnumPageFilesW
    except AttributeError:
        return None
    enumerate_files.argtypes = (callback, ctypes.c_void_p)
    if not enumerate_files(receive, None):
        return None
    return sum(files) * page_size // MIB


def host():
    counters = Performance()
    counters.size = ctypes.sizeof(counters)
    if not ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(counters), counters.size):
        raise OSError("Windows host memory counters are unavailable")
    sample = {
        key: getattr(counters, key) * counters.page_size // MIB
        for key in ("commit", "limit", "ram", "available", "cache")
    }
    sample["pagefile_used"] = pagefile_usage(counters.page_size)
    return sample


def pressure(sample, *, launch=False, budget=INKLING_COMMIT_BUDGET_MIB):
    free_commit = sample["limit"] - sample["commit"]
    ram_floor = 10 * 1024 if launch else 2048
    reserve = max(4096, sample["limit"] // 10)
    commit_floor = budget + reserve if launch else reserve
    if sample["available"] < ram_floor:
        return "Windows physical RAM margin"
    if free_commit < commit_floor:
        return "Windows commit margin"
    return None


def run(report, stop_file, command, budget):
    started = time.monotonic()
    with report.open("x", encoding="utf-8") as trace:
        first = host()
        print(json.dumps(first), file=trace, flush=True)
        reason = pressure(first, launch=True, budget=budget)
        if reason:
            raise SystemExit(f"Launch blocked by {reason}")
        with subprocess.Popen(command) as child:
            try:
                while child.poll() is None:
                    stats = host()
                    stats["elapsed"] = round(time.monotonic() - started, 3)
                    print(json.dumps(stats), file=trace, flush=True)
                    reason = pressure(stats)
                    if reason:
                        raise RuntimeError(f"Stopped by {reason}")
                    time.sleep(0.5)
            except (KeyboardInterrupt, OSError, RuntimeError):
                stop_file.touch(exist_ok=True)
                try:
                    child.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    child.terminate()
                    child.wait()
                raise
            return child.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--stop-file", type=Path)
    parser.add_argument("--commit-budget-mib", type=int, default=INKLING_COMMIT_BUDGET_MIB)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not args.command:
        print(json.dumps(host()))
        return 0
    if not args.report or not args.stop_file or args.stop_file.exists():
        parser.error("Use a new report and stop marker for a supervised command")
    if args.commit_budget_mib < INKLING_COMMIT_BUDGET_MIB:
        parser.error("The full-weight fixture needs a 21 GiB minimum launch budget")
    command = args.command[1:] if args.command[0] == "--" else args.command
    return run(args.report, args.stop_file, command, args.commit_budget_mib)


if __name__ == "__main__":
    raise SystemExit(main())
