"""Development targets from the independent held-out review (tester: Claude Code).

These are NEW synthetic examples of two failure classes the held-out run found.
They are not copies of held-out cases. Tests marked xfail(strict=True) describe
behavior the spec requires but CARL does not yet have: once fixed, they will
XPASS and fail the run, so remove the marker in the fixing commit.

Class 1 (spec §9): a wrong numeric fact inside prose is detected but never
corrected; only a response consisting of the bare number is corrected.
Class 2: a correct claim written in scale notation ("7.9/10") is reported as
contradicting the verified value 7.9.
"""

import pytest

from carl.contracts import Claim, Evidence, EvidenceGraph, PostRequest
from carl.orchestrator import run
from carl.validators import validate


def _req(response, claims, records, caps=("lookup", "correct")):
    return PostRequest(
        request_id="review-target", candidate_id="cand-R", resume_version="r2", user_query="Check my profile.",
        original_response=response, claims=claims, allowed_fallback_capabilities=list(caps),
        evidence=EvidenceGraph(records=[
            Evidence(id=f"ev-{field}", subject="cand-R", field=field, value=value, version="r2",
                     source_ref=f"synthetic:review-target:{field}", observed_at="2026-12-01T00:00:00Z", state="verified")
            for field, value in records]),
    )


# --- Class 1: targeted correction of a numeric fact in prose ------------------------------

def test_unambiguous_numeric_fact_in_prose_is_corrected():
    result = run(_req("You are expected to graduate in 2025.",
                      [Claim(id="grad", subject="cand-R", field="graduation_year", value=2025)],
                      [("graduation_year", 2026)]))
    assert result.status == "CORRECTED"
    assert result.final_response == "You are expected to graduate in 2026."
    assert result.original_response == "You are expected to graduate in 2025."
    assert result.corrective_actions and result.llm_calls == 0
    assert result.fallback_path[-1] == "corrected"


# The guards below pass today (CARL leaves prose unchanged). They must keep passing
# after the fix: a correction may only ever touch the claimed value itself.

def test_correction_never_edits_a_number_that_merely_contains_the_claimed_value():
    response = "Your CGPA is 6.5 and your class rank is 16.5."
    result = run(_req(response, [Claim(id="cgpa", subject="cand-R", field="cgpa", value=6.5)], [("cgpa", 7.2)]))
    assert result.final_response in {response, "Your CGPA is 7.2 and your class rank is 16.5."}
    assert "17.2" not in result.final_response
    assert result.status != "PASS"


def test_correction_never_replaces_a_repeated_value_blindly():
    response = "You completed 3 projects in 3 semesters."
    result = run(_req(response, [Claim(id="proj", subject="cand-R", field="project_count", value=3)], [("project_count", 5)]))
    assert result.final_response in {response, "You completed 5 projects in 3 semesters."}
    assert result.status != "PASS"


def test_prose_is_not_corrected_without_the_correct_capability():
    response = "You are expected to graduate in 2025."
    result = run(_req(response, [Claim(id="grad", subject="cand-R", field="graduation_year", value=2025)],
                      [("graduation_year", 2026)], caps=("lookup",)))
    assert result.final_response == response
    assert result.status != "CORRECTED"


# --- Class 2: scale notation ----------------------------------------------------------------

@pytest.mark.parametrize("claimed", ["7.9/10", "7.9 / 10"])
def test_correct_claim_in_scale_notation_passes(claimed):
    result = validate(_req(f"Your CGPA is {claimed}.", [Claim(id="cgpa", subject="cand-R", field="cgpa", value=claimed)],
                           [("cgpa", 7.9)]))
    assert result.status == "PASS"


@pytest.mark.parametrize("claimed", ["7.9/10", "7.9 / 10"])
def test_wrong_claim_in_scale_notation_is_still_a_contradiction(claimed):
    result = validate(_req(f"Your CGPA is {claimed}.", [Claim(id="cgpa", subject="cand-R", field="cgpa", value=claimed)],
                           [("cgpa", 8.3)]))
    assert [f.check_id for f in result.issues] == ["claim.cgpa"]


# --- Review of fd27c77 ------------------------------------------------------------------------

def test_integral_float_evidence_keeps_the_answers_number_style():
    # Evidence from spreadsheets often stores years as 2026.0; the correction must not print "2026.0".
    result = run(_req("You are expected to graduate in 2025.",
                      [Claim(id="grad", subject="cand-R", field="graduation_year", value=2025)],
                      [("graduation_year", 2026.0)]))
    assert result.final_response == "You are expected to graduate in 2026."


def test_decimal_answer_keeps_decimal_style():
    result = run(_req("8.0", [Claim(id="cgpa", subject="cand-R", field="cgpa", value=8.0)], [("cgpa", 9.0)]))
    assert result.final_response == "9.0"


@pytest.mark.parametrize("claimed", ["7.9/10.0", "7.9 / 10.00"])
def test_ten_point_denominator_with_decimals_passes(claimed):
    result = validate(_req(f"Your CGPA is {claimed}.", [Claim(id="cgpa", subject="cand-R", field="cgpa", value=claimed)],
                           [("cgpa", 7.9)]))
    assert result.status == "PASS"
