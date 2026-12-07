import pytest
from pydantic import ValidationError

from carl.contracts import Budget, EvidenceGraph, PostRequest, PostResult, PreRequest


def test_boundaries_round_trip_independently():
    pre = PreRequest(request_id="synthetic-01", user_query="What is my CGPA?")
    post = PostRequest(**pre.model_dump(), original_response="Unknown")
    assert PostRequest.model_validate_json(post.model_dump_json()) == post
    assert not post.external_model_consent
    assert post.budget.max_correction_calls == 0


def test_graph_rejects_dangling_links():
    with pytest.raises(ValidationError, match="existing records"):
        EvidenceGraph(links=[{"source": "a", "target": "b", "relation": "supports"}])


def test_budget_rejects_unbounded_retry():
    with pytest.raises(ValidationError):
        Budget(max_correction_calls=2)


def test_missing_evidence_can_be_expressed_without_invented_usage():
    result = PostResult(
        request_id="synthetic-01",
        original_response="Your CGPA is 8.47.",
        final_response="CGPA needs verification.",
        status="NEEDS_EVIDENCE",
        checks_performed=["candidate.cgpa"],
        unresolved=[{"check_id": "candidate.cgpa", "reason": "No verified CGPA", "missing_evidence_keys": ["candidate.cgpa"]}],
        execution_duration_ms=1,
    )
    assert result.unresolved[0].missing_evidence_keys == ["candidate.cgpa"]
    assert result.token_usage is None
