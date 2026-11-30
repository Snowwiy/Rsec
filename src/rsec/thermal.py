"""Run only the tiny CUDA validations with selected-device thermal supervision."""

import argparse
import csv
import math
import os
import signal
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path

from rsec.utils import write_json

METRICS = (
    "uuid",
    "temperature.gpu",
    "memory.used",
    "utilization.gpu",
    "clocks.sm",
    "power.draw",
    "enforced.power.limit",
    "fan.speed",
    "pcie.link.gen.current",
    "pcie.link.width.current",
    "clocks_event_reasons.hw_thermal_slowdown",
    "clocks_event_reasons.sw_thermal_slowdown",
)
THERMAL_FLAGS = METRICS[-2:]


def sample(uuids):
    run = subprocess.run(
        ["nvidia-smi", "--query-gpu=" + ",".join(METRICS), "--format=csv,noheader,nounits"],
        text=True,
        capture_output=True,
        timeout=4,
        check=True,
    )
    rows = {}
    for row in csv.reader(run.stdout.splitlines(), skipinitialspace=True):
        if row and row[0] in uuids:
            values = dict(zip(METRICS, row, strict=True))
            temp = float(values["temperature.gpu"])
            if not math.isfinite(temp) or not 0 < temp < 150:
                raise ValueError("Invalid thermal sensor")
            values["temperature.gpu"] = temp
            rows[row[0]] = values
    if len(rows) != len(uuids):
        raise ValueError("Selected GPU is unavailable or thermal telemetry is incomplete")
    return rows


def supervise(uuids, directory, warn=80, stop=85, *, mode=None, watch=None):
    if len(uuids) not in (1, 2) or len(set(uuids)) != len(uuids) or not 0 < warn < stop <= 85:
        raise ValueError("Select distinct devices and conservative thermal thresholds")
    if len(uuids) == 2 and os.name != "posix":
        raise ValueError("Use WSL2/Linux for NCCL")
    directory = Path(directory)
    mode = mode or ("ddp" if len(uuids) == 2 else "single")
    single_modes = {"single", "compare"}
    dual_modes = {"nccl", "ddp", "fsdp", "independent"}
    if mode not in (single_modes if len(uuids) == 1 else dual_modes):
        raise ValueError("Validation mode does not match the selected GPU count")
    module = ["rsec.cli", "gpu", "validate", "--output", str(directory / "single")]
    if mode == "compare":
        module = [
            "rsec.cli",
            "gpu",
            "validate",
            "--mode",
            mode,
            "--output",
            str(directory / "compare.json"),
        ]
    elif mode in dual_modes:
        module = [
            "torch.distributed.run",
            "--standalone",
            "--nproc-per-node=2",
            "--module",
            "rsec.cli",
            "gpu",
            "validate",
            "--mode",
            mode,
            "--output",
            str(directory / f"{mode}.json"),
        ]
    return supervise_process(
        uuids, directory, [sys.executable, "-m", *module], warn=warn, stop=stop, watch=watch
    )


def memory_snapshot(pid=None):
    wanted = {"MemAvailable", "Cached", "SwapFree", "SwapTotal"}
    values = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        name, value = line.split(":", 1)
        if name in wanted:
            values[name] = int(value.split()[0]) * 1024
    if values.keys() != wanted:
        raise ValueError("WSL memory telemetry is incomplete")
    if pid:
        status = Path(f"/proc/{pid}/status")
        try:
            for line in status.read_text().splitlines():
                name, _, value = line.partition(":")
                if name in {"VmRSS", "VmSwap", "RssAnon", "VmData"}:
                    values[name] = int(value.split()[0]) * 1024
        except FileNotFoundError:
            pass
    return values


def supervise_process(
    uuids, directory, argv, *, warn=80, stop=85, watch=None, timeout=180, memory_guard=False
):
    """Limit the worker's visible devices and abort on telemetry loss or overheating."""
    watched = list(dict.fromkeys([*uuids, *(watch or [])]))
    if (
        not uuids
        or len(set(uuids)) != len(uuids)
        or not 0 < warn < stop <= 85
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise ValueError("Select distinct devices, a deadline and conservative thermal thresholds")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    proc = None
    started = time.monotonic()
    samples = []
    status = "interrupted"
    reason = None
    marker = os.environ.get("RSEC_ABORT_FILE")
    original_swap = None
    try:
        while True:
            rows = sample(watched)
            hottest = max(row["temperature.gpu"] for row in rows.values())
            samples.append(
                {"elapsed": time.monotonic() - started, "devices": rows, "warning": hottest >= warn}
            )
            if memory_guard:
                memory = memory_snapshot(proc.pid if proc is not None else None)
                samples[-1]["memory"] = memory
                if proc is None:
                    original_swap = memory["SwapFree"]
                    if memory["MemAvailable"] < 14 * 1024**3:
                        raise RuntimeError("WSL memory before launch is below 14 GiB")
                elif memory["MemAvailable"] < 512 * 1024**2:
                    raise RuntimeError("WSL available memory is below 512 MiB")
                if original_swap - memory["SwapFree"] > 1024**3:
                    raise RuntimeError("WSL swap grew by more than 1 GiB")
            if marker and Path(marker).exists():
                raise RuntimeError("Windows host requested a safety stop")
            if any(
                str(row.get(flag, "")).casefold() in {"active", "yes"}
                for row in rows.values()
                for flag in THERMAL_FLAGS
            ):
                raise RuntimeError("GPU thermal throttling detected")
            if hottest >= stop or time.monotonic() - started > timeout:
                raise RuntimeError("Thermal or time limit reached")
            if hottest >= warn and (len(samples) == 1 or not samples[-2]["warning"]):
                print("GPU temperature warning", file=sys.stderr, flush=True)
            if proc is None:
                proc = subprocess.Popen(
                    argv,
                    env={**os.environ, "CUDA_VISIBLE_DEVICES": ",".join(uuids)},
                    start_new_session=os.name == "posix",
                )
            elif proc.poll() is not None:
                if proc.returncode:
                    raise RuntimeError(f"CUDA validation exited with {proc.returncode}")
                status = "completed"
                return
            time.sleep(1)
    except (RuntimeError, OSError, ValueError) as error:
        reason = str(error)
        raise
    finally:
        if proc is not None and proc.poll() is None:
            if os.name == "posix" and not memory_guard:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            elif os.name == "posix":
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    with suppress(ProcessLookupError):
                        os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
                except ProcessLookupError:
                    proc.wait()
            else:
                proc.kill()
                proc.wait()
        write_json(
            directory / "thermal.json",
            {
                "status": status,
                "warning_c": warn,
                "stop_c": stop,
                "samples": samples,
                "reason": reason,
            },
        )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--uuid", action="append", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--mode", choices=("single", "nccl", "ddp", "fsdp", "compare", "independent"))
    p.add_argument("--watch-uuid", action="append")
    p.add_argument("--warn", type=float, default=80)
    p.add_argument("--stop", type=float, default=85)
    a = p.parse_args()
    supervise(a.uuid, a.output, a.warn, a.stop, mode=a.mode, watch=a.watch_uuid)


if __name__ == "__main__":
    main()
