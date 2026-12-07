from carl.contracts import Claim, Evidence, EvidenceGraph, PostRequest
from carl.orchestrator import run
from carl.recovery import LocalEvidenceProvider


def case(answer="7.8", *, with_evidence=True, capabilities=("lookup", "correct")):
    graph = EvidenceGraph(records=[Evidence(
        id="fact", subject="candidate", field="cgpa", value=8.47, version="v1",
        observed_at="2026-01-01T00:00:00Z", state="verified", source_ref="synthetic:verified",
    )])
    return PostRequest(
        request_id="synthetic", candidate_id="candidate", resume_version="v1",
        user_query="What is my CGPA?", original_response=answer,
        evidence=graph if with_evidence else EvidenceGraph(),
        claims=[Claim(id="cgpa", subject="candidate", field="cgpa", value=8.47 if answer == "8.47" else 7.8)],
        allowed_fallback_capabilities=list(capabilities),
    ), LocalEvidenceProvider(graph)


class ForbiddenLookup:
    def lookup(self, *args, **kwargs):
        raise AssertionError("unexpected retrieval")


def test_pass_through_never_retrieves():
    request, _ = case("8.47")
    result = run(request, provider=ForbiddenLookup())
    assert result.status == "PASS"
    assert result.final_response == "8.47"
    assert result.llm_calls == 0


def test_recovery_then_correction_and_revalidation():
    request, provider = case(with_evidence=False)
    result = run(request, provider=provider)
    assert result.status == "CORRECTED"
    assert result.original_response == "7.8"
    assert result.final_response == "8.47"
    assert result.evidence_provenance == {"fact": "synthetic:verified"}
    assert result.fallback_path == ["deterministic_validation", "targeted_recovery",
                                    "revalidation", "deterministic_correction", "revalidation", "corrected"]


def test_prose_with_dependent_conclusion_is_not_rewritten():
    request, _ = case("Your CGPA is 7.8, so you qualify.")
    result = run(request, provider=ForbiddenLookup())
    assert result.final_response == request.original_response
    assert result.unresolved
    assert result.fallback_path[-1] == "safe_termination"


def test_disabled_recovery_preserves_uncertainty():
    request, _ = case(with_evidence=False, capabilities=())
    result = run(request, provider=ForbiddenLookup())
    assert result.status == "NEEDS_EVIDENCE"


def test_provider_failure_terminates_without_retry():
    class Unavailable:
        calls = 0

        def lookup(self, *args, **kwargs):
            self.calls += 1
            raise OSError

    request, _ = case(with_evidence=False)
    provider = Unavailable()
    assert run(request, provider=provider).fallback_path[-1] == "recovery_failed"
    assert provider.calls == 1
