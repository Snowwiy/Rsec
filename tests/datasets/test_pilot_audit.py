import pytest

from rsec.datasets.pilot_audit import audit, recommendation, training_hold
from rsec.datasets.release import curate, export_sft
from rsec.datasets.schema import Candidate, content_hash
from rsec.errors import RsecError
from rsec.utils import digest, jsonl


def test_frozen_pilot_has_bilingual_hash_bound_review_proposals():
    result = audit()
    assert result["rows"] == result["generic_validation_rows"] == result["held_rights"] == 64
    assert result["bilingual_metadata_mismatches"] == result["contaminated_ids"] == []
    proposals = result["recommendations"]
    assert len(proposals) == 6
    assert {p["language"] for p in proposals} == {"es", "en"}
    for proposal in proposals:
        assert proposal["use"] == "review-only"
        assert (
            digest({k: v for k, v in proposal.items() if k != "revision_sha256"})
            == proposal["revision_sha256"]
        )
    assert {p["label"] for p in proposals if p["family"] == "pilot-024"} == {"insufficient"}
    assert {p["label"] for p in proposals if p["family"] == "pilot-031"} == {"insufficient"}


def test_original_rights_hold_blocks_release_even_with_legacy_attestations(
    tmp_path,
    subset,
    registry,
    decision_for,
):
    rows = [Candidate.model_validate(r) for r in subset]
    assert all(training_hold(row) for row in rows)
    selected = next(r for r in rows if r.origin_id == "pilot-024")
    assert recommendation(selected)["parent_sha256"] == content_hash(selected)
    with pytest.raises(RsecError, match="held for review"):
        export_sft(rows, tmp_path / "forbidden", registry, [], {}, 42, [])
    source, decisions = tmp_path / "rows.jsonl", tmp_path / "reviews.jsonl"
    jsonl(source, subset)
    jsonl(decisions, [decision_for(row) for row in rows])
    result = curate([source], tmp_path / "bundle", "held", decisions_path=decisions)
    assert result["sft_release"].startswith("BLOCKED")
    assert not (tmp_path / "bundle" / "sft").exists()
