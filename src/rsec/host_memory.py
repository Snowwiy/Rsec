"""Read the Windows supervisor heartbeat before allocating in a WSL worker."""

import json
import os
import time
from pathlib import Path

from rsec.errors import RsecError
from rsec.utils import bounded_read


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
