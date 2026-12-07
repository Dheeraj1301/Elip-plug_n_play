from pathlib import Path

import pytest

from evaluation.replay import ReplayCase, replay


def load_cases():
    fixture = Path(__file__).parents[1] / "evaluation" / "synthetic_smoke.jsonl"
    return [ReplayCase.model_validate_json(line) for line in fixture.read_text().splitlines()]


def test_replay_uses_every_case_in_each_variant():
    result = replay(load_cases())
    assert result["case_count"] == 4
    assert len(result["rows"]) == 12
    metrics = result["metrics"]
    assert metrics["baseline"]["fn"] == 3
    assert metrics["deterministic"]["tp"] == 3
    assert metrics["adaptive"]["correction_success_rate"] == pytest.approx(2 / 3)
    assert metrics["adaptive"]["false_intervention_rate"] == 0
    assert metrics["adaptive"]["evidence_reference_validity"] == 1
    assert metrics["adaptive"]["llm_calls"] == 0


def test_replay_refuses_mixed_splits():
    cases = load_cases()
    cases[-1] = cases[-1].model_copy(update={"split": "held_out"})
    with pytest.raises(ValueError, match="separately"):
        replay(cases)


def test_flagging_the_wrong_check_is_not_a_true_positive():
    # Review regression: the real error is the CGPA, but only an unrelated degree claim is flagged.
    case = load_cases()[0]
    request = case.request.model_validate({**case.request.model_dump(),
        "original_response": "Your CGPA is 7.8 and you hold a BTech.",
        "claims": [{"id": "degree", "subject": "candidate", "field": "degree", "value": "BTech"}],
        "evidence": {"records": [*case.request.evidence.model_dump()["records"],
                                 {"id": "deg", "subject": "candidate", "field": "degree", "value": "MTech",
                                  "version": "v1", "source_ref": "synthetic:deg",
                                  "observed_at": "2026-01-01T00:00:00Z", "state": "verified"}]},
    })
    wrong = ReplayCase.model_validate({**case.model_dump(), "case_id": "W1", "request": request.model_dump(),
                                       "expected_findings": ["claim.cgpa"], "accepted_final_responses": []})
    metrics = replay([wrong])["metrics"]["deterministic"]
    assert (metrics["tp"], metrics["fn"]) == (0, 1)
    assert metrics["missed_findings"] == 1 and metrics["unexpected_findings"] == 1
