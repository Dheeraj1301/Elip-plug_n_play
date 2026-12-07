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
    assert published == model.model_json_schema(), "run: python -m scripts.export_schemas"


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


# --- Phase 2 review -------------------------------------------------------

from carl.contracts import Claim, Rule  # noqa: E402
from carl.validators import validate  # noqa: E402


def _rec(id_, subject, field, value):
    return Evidence(**{**_evidence(id_), "subject": subject, "field": field, "value": value, "version": "v2"})


def _req(claims=(), records=(), rules=()):
    return PostRequest(request_id="r", candidate_id="cand", resume_version="v2", user_query="q",
                       original_response="r", claims=list(claims), preferences=list(rules),
                       evidence=EvidenceGraph(records=list(records)))


@pytest.mark.parametrize("claimed,verified", [(8.47, "8.47"), ("2027", 2027), (" 8.47 ", 8.47), ("8.5", 8.50)])
def test_numeric_string_and_number_with_same_value_pass(claimed, verified):
    result = validate(_req([Claim(id="c", subject="cand", field="cgpa", value=claimed)], [_rec("e", "cand", "cgpa", verified)]))
    assert result.status == "PASS"


@pytest.mark.parametrize("claimed,verified", [("7.8", 8.47), (7.8, "8.47"), ("nan", 8.47), ("high", 8.47), ("1", True)])
def test_numeric_string_mismatches_are_still_contradictions(claimed, verified):
    result = validate(_req([Claim(id="c", subject="cand", field="cgpa", value=claimed)], [_rec("e", "cand", "cgpa", verified)]))
    assert [f.check_id for f in result.issues] == ["claim.c"]


def test_duplicate_claim_and_rule_ids_are_rejected():
    with pytest.raises(ValidationError, match="claim IDs"):
        _req([Claim(id="c", subject="cand", field="cgpa", value=8.47), Claim(id="c", subject="cand", field="degree", value="BTech")])
    rule = Rule(id="x", kind="soft", criteria={"city": "Bengaluru"}, source_ref="s")
    with pytest.raises(ValidationError, match="rule IDs"):
        _req(rules=[rule, rule])


@pytest.mark.xfail(reason="OPEN: soft-preference mismatch is reported as an issue even when an exception permits the job", strict=True)
def test_spec_example_gurugram_exception_is_not_flagged():
    rules = [Rule(id="pref", kind="soft", criteria={"city": "Bengaluru"}, source_ref="s"),
             Rule(id="ggn", kind="exception", criteria={"when": {"city": "Gurugram"}, "requires": {"production_agents": True}}, source_ref="s")]
    result = validate(_req(rules=rules, records=[_rec("c", "job", "city", "Gurugram"), _rec("a", "job", "production_agents", True)]), job_id="job")
    assert result.issues == []


@pytest.mark.xfail(reason="OPEN: no city alias policy; Bengaluru vs Bangalore is reported as a contradiction", strict=True)
def test_city_aliases_are_not_contradictions():
    result = validate(_req([Claim(id="loc", subject="job", field="city", value="Bengaluru")], [_rec("e", "job", "city", "Bangalore")]))
    assert result.status == "PASS"
