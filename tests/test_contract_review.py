"""Regression tests from the Phase 0/1 review (tester: Claude Code)."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from carl.contracts import Evidence, EvidenceGraph, PostRequest, PostResult, PreRequest, PreResult

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = {
    "pre_request.schema.json": PreRequest,
    "pre_result.schema.json": PreResult,
    "request.schema.json": PostRequest,
    "result.schema.json": PostResult,
}


@pytest.mark.parametrize("name,model", SCHEMAS.items())
def test_published_json_schema_matches_pydantic_contract(name, model):
    # Hosts integrate through the JSON schema; it must not drift from the code that validates them.
    published = json.loads((ROOT / "contracts" / name).read_text(encoding="utf-8"))
    assert published == model.model_json_schema(), f"run: python scripts/export_schemas.py"


def _evidence(id_, observed_at="2026-12-07T10:00:00+05:30", **kw):
    return {"id": id_, "subject": "cand-1", "field": "cgpa", "value": 8.47, "version": "1",
            "source_ref": "synthetic", "observed_at": observed_at, "state": "verified", **kw}


def test_evidence_timestamps_must_be_timezone_aware():
    # Naive and aware datetimes cannot be compared, which breaks "outdated" ordering later.
    with pytest.raises(ValidationError):
        Evidence(**_evidence("e1", observed_at="2026-12-07T10:00:00"))


def test_graph_rejects_self_links():
    with pytest.raises(ValidationError):
        EvidenceGraph(records=[_evidence("e1")], links=[{"source": "e1", "target": "e1", "relation": "supersedes"}])


def test_graph_rejects_supersedes_cycles():
    # A cycle would make "find the latest version" traversal loop forever.
    with pytest.raises(ValidationError, match="cycle"):
        EvidenceGraph(
            records=[_evidence("e1"), _evidence("e2")],
            links=[{"source": "e1", "target": "e2", "relation": "supersedes"},
                   {"source": "e2", "target": "e1", "relation": "supersedes"}],
        )


def test_graph_allows_supersedes_chain():
    EvidenceGraph(
        records=[_evidence("e1"), _evidence("e2"), _evidence("e3")],
        links=[{"source": "e3", "target": "e2", "relation": "supersedes"},
               {"source": "e2", "target": "e1", "relation": "supersedes"}],
    )


def _result(**kw):
    base = {"request_id": "r1", "original_response": "Your CGPA is 7.8.", "final_response": "Your CGPA is 7.8.",
            "status": "PASS", "checks_performed": ["candidate.cgpa"], "execution_duration_ms": 1}
    return PostResult(**{**base, **kw})


def test_pass_preserves_original_response():
    with pytest.raises(ValidationError):
        _result(final_response="Your CGPA is 8.47.")


def test_pass_cannot_carry_issues_or_unresolved():
    finding = {"check_id": "candidate.cgpa", "reason": "contradiction"}
    with pytest.raises(ValidationError):
        _result(issues=[finding])
    with pytest.raises(ValidationError):
        _result(unresolved=[finding])


def test_corrected_requires_a_change_and_an_action():
    with pytest.raises(ValidationError):
        _result(status="CORRECTED", corrective_actions=["replace cgpa"])  # response unchanged
    with pytest.raises(ValidationError):
        _result(status="CORRECTED", final_response="Your CGPA is 8.47.")  # no action recorded
    _result(status="CORRECTED", final_response="Your CGPA is 8.47.", corrective_actions=["cgpa 7.8 -> 8.47"])


def test_valid_pass_result():
    assert _result().status == "PASS"
