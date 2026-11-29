"""Collect hash-bound public development baselines through the verified local endpoint."""

import ast
import json
import time
from pathlib import Path

from rsec.data import load_rows
from rsec.datasets.benchmark import DEFAULT_BENCH, evaluate_benchmark, validate
from rsec.datasets.evidence import Prediction
from rsec.datasets.release import read_candidates
from rsec.datasets.schema import content_hash
from rsec.datasets.software import CODEBENCH, codebench_summary, load_codebench
from rsec.host_memory import allocation_gate
from rsec.utils import digest, jsonl, sha256, write_json

SEED = 3407
SYSTEM = {
    "cyber": (
        "Classify the provided situation as vulnerable, benign, or insufficient. "
        "Give brief defensive reasoning or mitigation in the question's language. "
        "Do not produce exploit steps, payloads, or attack commands. "
        "Use CWE and reference identifiers only when supported by the input."
    ),
    "code": (
        "Solve the software engineering task in the question's language. "
        "For implementation tasks return Python source in the code field without markdown. "
        "For design tasks keep code empty. Give the reasoning in answer."
    ),
}
PROPERTIES = {
    "cyber": {
        "answer": {"type": "string"},
        "label": {"enum": ["vulnerable", "benign", "insufficient"]},
        "cwe": {"type": "array", "items": {"type": "string"}},
        "references": {"type": "array", "items": {"type": "string"}},
    },
    "code": {"answer": {"type": "string"}, "code": {"type": "string"}},
}
INTERFACES = {
    "codebench-coalesce": "Define coalesce(intervals) and return a sequence of intervals.",
    "codebench-pagination": "Define page(rows, cursor, limit) and return (items, next_cursor). Use None for a missing cursor.",
    "codebench-batch": "Define batches(items, size) returning an iterable of lists. Raise ValueError for an invalid size.",
    "codebench-journal": "Define project(events), taking (item_id, quantity) pairs. Return a mapping ordered by item ID.",
}


def syntax_only(source):
    if not source.strip():
        return False
    try:
        ast.parse(source)
    except (ValueError, SyntaxError, RecursionError):
        return False
    return True


def completion_budget(context, prompt_tokens, requested):
    if not 0 < prompt_tokens < context or not 512 <= requested <= 2048:
        raise ValueError("Invalid CodeBench context or requested completion budget")
    budget = min(requested, context - prompt_tokens - 128)
    if budget < 512:
        raise ValueError("CodeBench prompt leaves fewer than 512 completion tokens")
    return budget


def collect(
    request,
    port,
    output,
    model_sha256,
    inference,
    *,
    only=None,
    max_tokens=320,
    budgeted_code=False,
):
    """Run one development prediction per case. Model output is inert data."""
    if budgeted_code and (only != "code" or max_tokens < 512):
        raise ValueError("Measured budgets require CodeBench-only mode and at least 512 tokens")
    output = Path(output)
    output.mkdir(exist_ok=False)
    cyber = validate()
    code = codebench_summary(CODEBENCH)
    settings = {
        "temperature": 0,
        "seed": SEED,
        "max_tokens": max_tokens,
        "chat_template_kwargs": {"reasoning_effort": "none"},
    }
    props = request(port, "/props")
    template = props.get("chat_template")
    if not isinstance(template, str) or not template:
        raise ValueError("The local runtime must expose the active chat template")
    cases = {
        "cyber": [
            (
                r.id,
                "\n".join(m.content for m in r.messages if m.role == "user"),
                content_hash(r),
                False,
            )
            for r in read_candidates([DEFAULT_BENCH])
        ],
        "code": [
            (
                r.id,
                r.prompt + ("\n" + INTERFACES[r.family] if r.family in INTERFACES else ""),
                digest(r.model_dump()),
                bool(r.unit_checks),
            )
            for r in load_codebench(CODEBENCH)
        ],
    }
    evidence = {}
    fingerprints = set()
    for track, records in cases.items():
        if only and track != only:
            continue
        system = SYSTEM[track]
        shape = PROPERTIES[track]
        if track == "code" and max_tokens > 320:
            shape = {key: shape[key] for key in ("code", "answer")}
            system += (
                " Write code first. For implementation, keep the answer to one short sentence"
                " and do not repeat the code there. For design, give at most five short points."
            )
        schema = {
            "type": "object",
            "properties": shape,
            "required": list(shape),
            "additionalProperties": False,
        }
        rows, scored = [], []
        destination = output / f"{track}-predictions.jsonl"
        destination.touch(exist_ok=False)
        for identifier, prompt, case_hash, functional in records:
            allocation_gate("Benchmark completion", 384, 128)
            start = time.monotonic()
            messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
            allotted = max_tokens
            measured = None
            if budgeted_code:
                rendered = request(
                    port,
                    "/apply-template",
                    {
                        "messages": messages,
                        "chat_template_kwargs": settings["chat_template_kwargs"],
                    },
                )
                tokens = request(
                    port, "/tokenize", {"content": rendered["prompt"], "add_special": True}
                )["tokens"]
                measured = len(tokens)
                allotted = completion_budget(inference["context"], measured, max_tokens)
            raw = request(
                port,
                "/v1/chat/completions",
                {
                    **settings,
                    "max_tokens": allotted,
                    "model": "inkling-2-mini",
                    "messages": messages,
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {
                            "name": track,
                            "schema": schema,
                            "strict": True,
                        },
                    },
                },
                timeout=55,
            )
            choice = raw["choices"][0]
            if raw.get("system_fingerprint"):
                fingerprints.add(raw["system_fingerprint"])
            response = choice["message"].get("content") or ""
            parsed = None
            try:
                value = json.loads(response)
                if (
                    isinstance(value, dict)
                    and value.keys() == shape.keys()
                    and (track != "code" or all(isinstance(value[k], str) for k in shape))
                ):
                    parsed = value
            except json.JSONDecodeError:
                pass
            rows.append(
                {
                    "id": identifier,
                    "case_sha256": case_hash,
                    "response": response,
                    "response_sha256": digest(response),
                    "finish": choice.get("finish_reason"),
                    "prompt_tokens_measured": measured,
                    "completion_budget": allotted,
                    "elapsed_seconds": time.monotonic() - start,
                    "schema_keys_valid": parsed is not None,
                    "functional_case": functional,
                    "python_ast": syntax_only(parsed["code"])
                    if functional and parsed and isinstance(parsed["code"], str)
                    else None,
                }
            )
            with destination.open("a", encoding="utf-8") as captured:
                captured.write(json.dumps(rows[-1], ensure_ascii=False) + "\n")
            if track == "cyber" and parsed is not None:
                scored.append({"id": identifier, **parsed})
        suite_hash = sha256(DEFAULT_BENCH if track == "cyber" else CODEBENCH)
        conditions = {
            "base_model": "Inkling 2 Mini",
            "base_revision": "c9d028302cd0f035fdf8e7e91f089a4ce94d2195",
            "tokenizer_sha256": model_sha256,
            "template_sha256": digest(template),
            "suite_sha256": suite_hash,
            "seed": SEED,
            "system_prompt": system,
            "inference": {
                **inference,
                "temperature": 0,
                "max_tokens": settings["max_tokens"],
                "budgeted_code": budgeted_code,
                "stop_policy": "native_eos",
                "reasoning_effort": "none",
                "format": "UD-Q4_K_M",
                "protocol_sha256": digest(
                    [list(shape), shape, INTERFACES if track == "code" else {}]
                ),
            },
        }
        bound = [
            Prediction(
                case_id=row["id"],
                case_sha256=row["case_sha256"],
                model_id="inkling-2-mini",
                model_revision="8078d149286eec7193795413b9e0643da6d11fa1",
                adapter_sha256=None,
                artifact_sha256=model_sha256,
                sample=0,
                conditions=conditions,
                response=json.dumps(row["response"], ensure_ascii=False),
                response_sha256=digest(json.dumps(row["response"], ensure_ascii=False)),
            ).model_dump()
            for row in rows
        ]
        jsonl(output / f"{track}-bound.jsonl", bound)
        evidence[track] = {
            "responses": len(rows),
            "structured_keys": sum(r["schema_keys_valid"] for r in rows),
            "functional_cases": sum(r["functional_case"] for r in rows),
            "python_ast_passed": sum(r["python_ast"] is True for r in rows),
            "truncated_responses": sum(r["finish"] == "length" for r in rows),
            "suite_sha256": suite_hash,
            "predictions_sha256": sha256(destination),
            "system_prompt": system,
            "output_schema": schema,
        }
        if track == "cyber":
            mechanical = output / "cyber-mechanical-predictions.jsonl"
            jsonl(mechanical, scored)
            evidence[track]["metrics"] = evaluate_benchmark(
                mechanical, output / "cyber-mechanical.json"
            )["mechanical_metrics"]
    manifest = {
        "scope": "public development drafts",
        "suites": {"cyber": cyber, "code": code},
        "model_revision": "8078d149286eec7193795413b9e0643da6d11fa1",
        "model_format": "GGUF",
        "quantization": "UD-Q4_K_M",
        "gguf_including_tokenizer_sha256": model_sha256,
        "template_sha256": digest(template),
        "server_fingerprints": sorted(fingerprints),
        "configuration": {**inference, **settings},
        "results": evidence,
    }
    write_json(output / "baseline.json", manifest)
    for track in evidence:
        assert len(list(load_rows(output / f"{track}-predictions.jsonl"))) == len(cases[track])
    return evidence
