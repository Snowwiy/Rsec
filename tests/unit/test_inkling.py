from pathlib import Path
from runpy import run_path

import pytest

from rsec import inkling, inkling_run
from rsec.errors import RsecError
from rsec.inkling_lengths import checkpoint_pread, fixtures, plan
from rsec.utils import write_json


def test_representative_text_stays_inside_its_band_and_accumulation_keeps_the_pairs():
    targets = [128, 256, 512]
    texts, pairs = fixtures(targets, lambda prompt, response: f"{prompt} {response}", str.split)
    assert len(pairs) == len(texts) == 6
    for text, target in zip(texts, [128, 128, 256, 256, 512, 512], strict=True):
        assert target * 0.85 <= len(text.split()) <= target
    assert plan(targets, 1, True) == (2, 4, 6)
    assert plan(targets, 2, True) == (1, 2, 3)
    with pytest.raises(RsecError, match="prefix"):
        plan([512, 128], 1, True)


def test_checkpoint_reader_only_changes_local_weight_shards(tmp_path):
    from types import SimpleNamespace

    def reader(_, **kwargs):
        return kwargs["backend"]

    module = SimpleNamespace(safe_open=reader)
    root = tmp_path / "verified"
    with pytest.raises(RuntimeError, match="loading"):
        with checkpoint_pread(module, root):
            assert module.safe_open(root / "model.safetensors", backend="mmap") == "pread"
            assert module.safe_open(tmp_path / "outside.safetensors", backend="mmap") == "mmap"
            raise RuntimeError("loading failed")
    assert module.safe_open is reader


def test_host_guard_reserves_observed_weight_budget_before_launch():
    runner = Path(__file__).parents[2] / "scripts" / "inkling_host_guard.py"
    pressure = run_path(runner)["pressure"]
    sample = {"limit": 53990, "commit": 27500, "available": 20500, "ram": 32690}
    assert pressure(sample, launch=True) == "Windows commit margin"
    assert pressure(sample) is None
    assert pressure({**sample, "commit": 24500}, launch=True) is None
    assert pressure({**sample, "commit": 49000}) == "Windows commit margin"


def test_budgeted_code_keeps_raw_truncated_output_and_binds_measured_prompt(tmp_path):
    from rsec.inkling_baseline import collect, completion_budget

    assert completion_budget(4096, 2800, 2048) == 1168
    with pytest.raises(ValueError, match="fewer than 512"):
        completion_budget(4096, 3600, 2048)
    budgets = []

    def request(port, path, payload=None, **kwargs):
        if path == "/props":
            return {"chat_template": "fixture"}
        if path == "/apply-template":
            assert len(payload["messages"]) == 2
            return {"prompt": "templated"}
        if path == "/tokenize":
            return {"tokens": [1] * 2800}
        budgets.append(payload["max_tokens"])
        return {"choices": [{"finish_reason": "length", "message": {"content": '{"code":'}}]}

    result = collect(
        request,
        1,
        tmp_path / "baseline",
        "a" * 64,
        {"context": 4096},
        only="code",
        max_tokens=2048,
        budgeted_code=True,
    )
    assert budgets == [1168] * 12
    assert result["code"]["truncated_responses"] == 12


def test_inference_aggregates_global_and_sliding_window_kv_buffers():
    script = Path(__file__).parents[2] / "scripts" / "inkling_inference_probe.py"
    parse = run_path(script)["kv_allocations"]
    log = (
        "llama_kv_cache: CUDA0 KV buffer size = 272.00 MiB\n"
        "llama_kv_cache: CUDA1 KV buffer size = 272.00 MiB\n"
        "llama_kv_cache: CUDA0 KV buffer size = 73.31 MiB\n"
        "llama_kv_cache: CUDA1 KV buffer size = 54.19 MiB\n"
    )
    assert parse(log) == {"CUDA0": 345.31, "CUDA1": 326.19}


def test_progressive_resume_requires_complete_unmodified_local_checkpoint(tmp_path):
    profile = {"rank": 8}
    with pytest.raises(RsecError, match="progressive"):
        inkling_run.validate_plan([5, 25], None, None, 512, 8)
    with pytest.raises(RsecError, match="complete"):
        inkling_run.checkpoint_files(tmp_path)
    for name in inkling_run.REQUIRED:
        (tmp_path / name).write_text(name)
    write_json(
        tmp_path / inkling_run.RECORD,
        {
            "step": 5,
            "profile": profile,
            "files": inkling_run.checkpoint_files(tmp_path),
        },
    )
    assert inkling_run.recover(tmp_path, profile, [5, 10])[1]["step"] == 5
    (tmp_path / "optimizer.pt").write_text("tampered")
    with pytest.raises(RsecError, match="integrity"):
        inkling_run.recover(tmp_path, profile, [5, 10])


def configuration():
    return {
        "model_type": inkling.MODEL_TYPE,
        "architectures": [inkling.ARCHITECTURE],
        "quantization_config": {
            "quant_method": "bitsandbytes",
            "bnb_4bit_quant_type": "nf4",
            "bnb_4bit_use_double_quant": True,
            "load_in_4bit": True,
            "llm_int8_skip_modules": sorted(inkling.PRESERVE_16_BIT),
        },
    }


def test_inkling_requires_native_architecture_and_preserved_loop_gates():
    config = configuration()
    inkling.validate_quantization(config)
    config["quantization_config"]["llm_int8_skip_modules"].remove("q_message_gate.down_proj")
    with pytest.raises(RsecError, match="preserve the message gates"):
        inkling.validate_quantization(config)
    config = configuration()
    config["auto_map"] = {"AutoModel": "remote.Code"}
    with pytest.raises(RsecError, match="installed Transformers"):
        inkling.validate_quantization(config)


def test_inkling_rejects_missing_experts_quantized_gate_and_external_shards():
    weight_map = {}
    for i, key in enumerate(sorted(inkling.EXPERT_PROJECTIONS)):
        name = tuple(inkling.SHARDS)[i % 4]
        for suffix in ("", ".nested_absmax", ".quant_state.bitsandbytes__nf4"):
            weight_map[key + suffix] = name
    weight_map.update(dict.fromkeys(inkling.STORED_GATE_DTYPES, name))
    inkling.validate_index(weight_map)
    tensor, original = next(iter(weight_map.items()))
    weight_map[tensor] = "../unexpected.safetensors"
    with pytest.raises(RsecError, match="four fixed local shards"):
        inkling.validate_index(weight_map)
    weight_map[tensor] = original
    weight_map["model.q_message_gate.down_proj.weight.quant_state.bitsandbytes__nf4"] = original
    with pytest.raises(RsecError, match="quantized loop message gate"):
        inkling.validate_index(weight_map)
    weight_map.pop("model.q_message_gate.down_proj.weight.quant_state.bitsandbytes__nf4")
    weight_map.pop(next(iter(inkling.STORED_GATE_DTYPES)))
    with pytest.raises(RsecError, match="Missing one or more loop message gate"):
        inkling.validate_index(weight_map)
    weight_map.pop(tensor)
    with pytest.raises(RsecError, match="double-NF4 metadata"):
        inkling.validate_index(weight_map)


def test_inkling_smoke_rejects_ddp_and_unbounded_steps_before_loading(tmp_path, monkeypatch):
    monkeypatch.setenv("WORLD_SIZE", "2")
    with pytest.raises(RsecError, match="single-process layer split"):
        inkling.smoke(tmp_path / "missing", tmp_path / "output")
    with pytest.raises(RsecError, match="four steps"):
        inkling.smoke(tmp_path / "missing", tmp_path / "output", steps=5)
    assert not (tmp_path / "output").exists()


def test_code_baseline_preserves_truncation_and_binds_the_retry_profile(tmp_path):
    import json

    from rsec.inkling_baseline import collect

    calls = []

    def request(port, path, payload=None, **kwargs):
        if path == "/props":
            return {"chat_template": "fixture"}
        calls.append(payload)
        return {
            "choices": [
                {
                    "finish_reason": "length",
                    "message": {"content": '{"code":"unfinished'},
                }
            ]
        }

    result = collect(
        request, 1, tmp_path / "baseline", "a" * 64, {"context": 4096}, only="code", max_tokens=640
    )
    assert set(result) == {"code"}
    assert result["code"]["truncated_responses"] == 12
    assert result["code"]["structured_keys"] == 0
    assert {payload["max_tokens"] for payload in calls} == {640}
    assert all("Write code first" in request["messages"][0]["content"] for request in calls)
    evidence = (tmp_path / "baseline" / "code-bound.jsonl").read_text().splitlines()
    assert json.loads(evidence[0])["conditions"]["inference"]["max_tokens"] == 640
