from carl.adapters import preprocess
from carl.contracts import Evidence, EvidenceGraph, PostRequest, PreRequest, Rule
from carl.orchestrator import run


def test_preprocessing_is_independent_of_postprocessing():
    rule = Rule(id="degree", kind="mandatory", criteria={"degree": "BTech"}, source_ref="synthetic:jd")
    result = preprocess(PreRequest(request_id="pre", user_query="  Do I\n qualify?  ",
                                   candidate_id="candidate", preferences=[rule]))
    assert result.normalized_query == "Do I qualify?"
    assert result.applicable_checks == ["eligibility.degree"]
    assert result.required_evidence_keys == ["candidate.degree"]
    assert result.applicable_constraints == [rule]


def test_supported_prose_is_checked_but_dependent_prose_abstains():
    evidence = EvidenceGraph(records=[Evidence(
        id="cgpa", subject="candidate", field="cgpa", value=8.47, version="v1",
        observed_at="2026-01-01T00:00:00Z", state="verified", source_ref="synthetic:resume",
    )])
    request = PostRequest(request_id="post", candidate_id="candidate", user_query="What is my CGPA?",
                          original_response="Your CGPA is 7.8.", evidence=evidence,
                          allowed_fallback_capabilities=["correct"])
    result = run(request)
    assert result.issues[0].check_id == "claim.cgpa"
    assert result.final_response == request.original_response
    complex_answer = request.model_copy(update={"original_response": "Your CGPA is 7.8, so you qualify."})
    assert run(complex_answer).status == "NEEDS_EVIDENCE"
    assert run(request.model_copy(update={"original_response": "Your CGPA is 8.47."})).status == "PASS"
