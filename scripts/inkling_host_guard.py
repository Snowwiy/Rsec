"""Measure and bound host memory around a single Windows-to-WSL validation."""

import argparse
import ctypes
import json
import os
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

from rsec.host_memory import PressureWindow, reserve_reason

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


class ProcessMemory(ctypes.Structure):
    _fields_ = [("size", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [
        (key, ctypes.c_size_t)
        for key in (
            "peak_rss",
            "rss",
            "peak_paged",
            "paged",
            "peak_nonpaged",
            "nonpaged",
            "pagefile",
            "peak_pagefile",
            "private",
        )
    ]


def launcher_private_mib(pid):
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x0410, False, pid)
    if not handle:
        return None
    try:
        memory = ProcessMemory()
        memory.size = ctypes.sizeof(memory)
        ok = ctypes.windll.psapi.GetProcessMemoryInfo(
            ctypes.c_void_p(handle), ctypes.byref(memory), memory.size
        )
        return memory.private // MIB if ok else None
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))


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
    return reserve_reason(sample, budget if launch else 0, 10 * 1024 if launch else 2048)


def publish(path, sample, ready):
    pending = path.with_suffix(".tmp")
    pending.write_text(
        json.dumps({**sample, "observed_at": time.time(), "ready": ready}), encoding="utf-8"
    )
    os.replace(pending, path)


def child_environment(snapshot, stop_file):
    return {
        **os.environ,
        "RSEC_MEMORY_SNAPSHOT": str(snapshot.resolve()),
        "RSEC_ABORT_FILE": str(stop_file.resolve()),
        "WSLENV": ":".join(
            [
                item
                for item in os.environ.get("WSLENV", "").split(":")
                if item
                and item.partition("/")[0] not in {"RSEC_ABORT_FILE", "RSEC_MEMORY_SNAPSHOT"}
            ]
            + ["RSEC_ABORT_FILE/p", "RSEC_MEMORY_SNAPSHOT/p"]
        ),
    }


@contextmanager
def exclusive_session():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel.CreateMutexW(None, False, "Local\\Rsec-Inkling-MemoryGuard")
    status = ctypes.get_last_error()
    if not handle:
        raise OSError("Cannot acquire the local Rsec workload lock")
    try:
        if status == 183:
            raise RuntimeError("A guarded Rsec workload is already running in this session")
        yield
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))


def run(report, stop_file, command, budget):
    started = time.monotonic()
    snapshot = report.with_suffix(".heartbeat.json")
    if len({p.resolve() for p in (report, snapshot, stop_file, snapshot.with_suffix(".tmp"))}) != 4:
        raise ValueError("Use distinct report, heartbeat and stop paths")
    if snapshot.exists() or snapshot.with_suffix(".tmp").exists():
        raise FileExistsError("Choose a new heartbeat path")
    window = PressureWindow()
    warned = False
    with report.open("x", encoding="utf-8") as trace:
        first = host()
        print(json.dumps(first), file=trace, flush=True)
        reason = pressure(first, launch=True, budget=budget)
        if reason:
            raise SystemExit(f"Launch blocked by {reason}")
        publish(snapshot, first, True)
        with subprocess.Popen(command, env=child_environment(snapshot, stop_file)) as child:
            try:
                while child.poll() is None:
                    stats = host()
                    stats["elapsed"] = round(time.monotonic() - started, 3)
                    stats["launcher_pid"] = child.pid
                    stats["launcher_private_mib"] = launcher_private_mib(child.pid)
                    warning, sustained = window.observe(stats, time.monotonic())
                    stats["warning"] = warning
                    print(json.dumps(stats), file=trace, flush=True)
                    reason = pressure(stats) or sustained
                    publish(snapshot, stats, not reason)
                    if reason:
                        raise RuntimeError(f"Stopped by {reason}")
                    if warning and not warned:
                        print("Windows memory above the 85% warning threshold", flush=True)
                    warned = warning
                    time.sleep(0.5)
            except (KeyboardInterrupt, OSError, RuntimeError):
                stop_file.touch(exist_ok=True)
                try:
                    child.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    child.terminate()
                    child.wait()
                raise
            finally:
                # A stale or deliberately disarmed lease cannot authorize later allocations.
                publish(snapshot, {}, False)
            return child.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--stop-file", type=Path)
    parser.add_argument("--commit-budget-mib", type=int, default=INKLING_COMMIT_BUDGET_MIB)
    parser.add_argument("--authorize-physical", action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not args.command:
        print(json.dumps(host()))
        return 0
    if not args.authorize_physical:
        parser.error("Physical workloads require explicit operator authorization")
    if not args.report or not args.stop_file or args.stop_file.exists():
        parser.error("Use a new report and stop marker for a supervised command")
    if args.commit_budget_mib < INKLING_COMMIT_BUDGET_MIB:
        parser.error("The full-weight fixture needs a 21 GiB minimum launch budget")
    command = args.command[1:] if args.command[0] == "--" else args.command
    if not command:
        parser.error("Supply the supervised command after --")
    with exclusive_session():
        return run(args.report, args.stop_file, command, args.commit_budget_mib)


if __name__ == "__main__":
    raise SystemExit(main())
