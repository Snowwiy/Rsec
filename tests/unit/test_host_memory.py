import json
from pathlib import Path
from runpy import run_path

import pytest

from rsec.errors import RsecError
from rsec.host_memory import PressureWindow, allocation_gate, reserve_reason


def test_absolute_and_sustained_pressure_are_independent():
    high = dict(limit=100000, commit=85000, ram=100000, available=7500)
    window = PressureWindow()
    assert reserve_reason(high, budget=6000) == "Windows commit margin"
    assert reserve_reason(high) is None
    assert window.observe(high, 2) == (True, None)
    assert window.observe(high, 4.9) == (True, None)
    assert window.observe(high, 5) == (True, "sustained Windows memory pressure")
    assert window.observe({**high, "available": 22000, "commit": 65000}, 5.1) == (False, None)
    assert window.observe({"commit": -1}, 6)[1] == "invalid Windows memory telemetry"


def test_worker_refuses_stale_disarmed_or_stopped_heartbeat(tmp_path, monkeypatch):
    from rsec import host_memory

    channel, stop = tmp_path / "sample.json", tmp_path / "abort"
    monkeypatch.setenv("RSEC_MEMORY_SNAPSHOT", str(channel))
    monkeypatch.setenv("RSEC_ABORT_FILE", str(stop))
    monkeypatch.setattr(host_memory.time, "time", lambda: 10)
    snapshot = dict(limit=60000, commit=20000, ram=32000, available=18000, observed_at=10)
    channel.write_text(json.dumps({**snapshot, "ready": True}))
    allocation_gate("prefill", 2000, 1000)
    with pytest.raises(RsecError, match="commit margin"):
        allocation_gate("weights", 37000)
    for adjustment in ({"observed_at": 4}, {"ready": False}, {"commit": "20000"}):
        channel.write_text(json.dumps({"ready": True, **snapshot, **adjustment}))
        with pytest.raises(RsecError, match="telemetry"):
            allocation_gate("prefill")
    channel.write_text(json.dumps({"ready": True, **snapshot}))
    stop.touch()
    with pytest.raises(RsecError, match="telemetry"):
        allocation_gate("prefill")


def test_launcher_uses_only_owned_process_with_lost_telemetry(tmp_path, monkeypatch):
    api = run_path(Path(__file__).parents[2] / "scripts/inkling_host_guard.py")["run"]
    actions = []

    class Launcher:
        pid = 83

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def poll(self):
            return None

        def wait(self, timeout):
            actions.append(("wait", timeout))

    snapshots = iter([dict(limit=60000, commit=20000, ram=32000, available=18000)])

    def sample():
        try:
            return next(snapshots)
        except StopIteration:
            raise OSError("sensor lost") from None

    def launch(command, *, env):
        assert command == ["owned-fixture"]
        assert "RSEC_MEMORY_SNAPSHOT/p" in env["WSLENV"]
        return Launcher()

    monkeypatch.setitem(api.__globals__, "host", sample)
    monkeypatch.setattr("subprocess.Popen", launch)
    with pytest.raises(OSError, match="sensor lost"):
        api(tmp_path / "report.jsonl", tmp_path / "stop", ["owned-fixture"], 21504)
    assert actions == [("wait", 15)]
    assert (tmp_path / "stop").exists()
    assert json.loads((tmp_path / "report.heartbeat.json").read_text())["ready"] is False
