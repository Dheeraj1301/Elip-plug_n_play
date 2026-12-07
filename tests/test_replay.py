from pathlib import Path
import json
import subprocess
import sys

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


def test_readiness_requires_exact_status_findings_and_answer():
    cases = load_cases()
    good = cases[0].model_copy(update={"expected_adaptive_status": "PASS"})
    wrong_status = cases[1].model_copy(update={"expected_adaptive_status": "NEEDS_EVIDENCE"})
    result = replay([good, wrong_status])["readiness"]
    assert result["exact_case_pass_rate"] == 0.5
    assert result["mismatches"] == [{"case_id": wrong_status.case_id, "dimensions": ["status"]}]
    assert replay(cases)["readiness"]["exact_case_pass_rate"] is None


def test_simulator_cli_recovers_evidence_from_file():
    root = Path(__file__).parents[1]
    response = subprocess.run([sys.executable, "-m", "carl", "evaluation/demo_request.json"],
                              cwd=root, capture_output=True, text=True, check=True)
    result = json.loads(response.stdout)
    assert result["status"] == "CORRECTED"
    assert result["final_response"] == "8.47"
    assert result["llm_calls"] == 0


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


@pytest.mark.parametrize("via_stdin", [False, True])
def test_simulator_cli_round_trips_non_ascii_utf8(tmp_path, via_stdin):
    # Review regression: on Windows the CLI crashed writing "₹" and rejected UTF-8 stdin.
    root = Path(__file__).parents[1]
    envelope = json.loads((root / "evaluation" / "demo_request.json").read_text(encoding="utf-8"))
    envelope["request"]["user_query"] = "मेरा CGPA क्या है?"
    envelope["request"]["original_response"] = "Offer: ₹12 LPA at Université de Montréal."
    data = json.dumps(envelope, ensure_ascii=False).encode("utf-8")
    path = tmp_path / "request.json"
    path.write_bytes(data)
    args = [sys.executable, "-m", "carl", "-" if via_stdin else str(path)]
    env = {**__import__("os").environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    response = subprocess.run(args, cwd=root, input=data if via_stdin else None, capture_output=True, env=env)
    assert response.returncode == 0, response.stderr.decode("utf-8", "replace")
    assert json.loads(response.stdout.decode("utf-8"))["original_response"] == envelope["request"]["original_response"]


def test_deterministic_and_adaptive_variants_see_the_same_extracted_claims():
    # Review regression: only run() extracted "Your CGPA is 7.8." into a claim, so the
    # deterministic variant missed it and the adaptive variant got credit for extraction.
    case = load_cases()[1]
    request = case.request.model_validate({**case.request.model_dump(), "original_response": "Your CGPA is 7.8.",
                                           "claims": []})
    claimless = ReplayCase.model_validate({**case.model_dump(), "case_id": "X1", "request": request.model_dump(),
                                           "expected_findings": ["claim.cgpa"], "accepted_final_responses": []})
    metrics = replay([claimless])["metrics"]
    assert metrics["deterministic"]["tp"] == metrics["adaptive"]["tp"] == 1
