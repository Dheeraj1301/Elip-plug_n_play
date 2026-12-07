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
