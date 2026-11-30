"""Read the Windows supervisor heartbeat before allocating in a WSL worker."""

import ctypes
import json
import os
import time
from pathlib import Path

from rsec.errors import RsecError
from rsec.utils import bounded_read

MIB = 1024**2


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


def process_memory_mib(pid):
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
        return (memory.private // MIB, memory.peak_rss // MIB) if ok else None
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))


def launcher_private_mib(pid):
    metrics = process_memory_mib(pid)
    return metrics[0] if metrics else None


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


def valid_sample(sample):
    keys = ("commit", "limit", "ram", "available")
    return (
        all(type(sample.get(key)) is int for key in keys)
        and 0 <= sample["commit"] <= sample["limit"]
        and 0 <= sample["available"] <= sample["ram"]
        and sample["limit"] > 0
        and sample["ram"] > 0
    )


def reserve_reason(sample, budget=0, ram_floor=2048):
    if not valid_sample(sample):
        return "invalid Windows memory telemetry"
    if sample["available"] < ram_floor:
        return "Windows physical RAM margin"
    if sample["limit"] - sample["commit"] < max(4096, sample["limit"] // 10) + budget:
        return "Windows commit margin"
    return None


class PressureWindow:
    """Warn at 85% and stop after three continuous seconds at 92%."""

    def __init__(self):
        self.high_since = None

    def observe(self, sample, now):
        if not valid_sample(sample):
            return False, "invalid Windows memory telemetry"
        ratio = max(sample["commit"] / sample["limit"], 1 - sample["available"] / sample["ram"])
        if ratio < 0.92:
            self.high_since = None
        elif self.high_since is None:
            self.high_since = now
        sustained = self.high_since is not None and now - self.high_since >= 3
        return ratio >= 0.85, "sustained Windows memory pressure" if sustained else None


def allocation_gate(stage, budget=0, ram_budget=0):
    channel = os.environ.get("RSEC_MEMORY_SNAPSHOT")
    if not channel:
        return
    marker = os.environ.get("RSEC_ABORT_FILE")
    try:
        if not marker or Path(marker).exists():
            raise ValueError
        sample = json.loads(bounded_read(Path(channel), 8192))
        age = time.time() - sample["observed_at"]
        if not -1 <= age <= 4 or sample.get("ready") is not True:
            raise ValueError
        reason = reserve_reason(sample, budget, ram_floor=2048 + ram_budget)
    except (RsecError, OSError, KeyError, TypeError, ValueError) as error:
        raise RsecError(f"{stage}: Windows memory telemetry is unavailable or stale") from error
    if reason:
        raise RsecError(f"{stage}: {reason}")
