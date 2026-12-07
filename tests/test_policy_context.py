import pytest

from carl.contracts import Claim, Evidence, EvidenceGraph, PostRequest, RequestContext, Rule
from carl.orchestrator import run
from carl.policy import PolicyCheck, ToolPolicy, ToolProposal, ToolScope, evaluate_tool
from carl.recovery import LocalEvidenceProvider


ACTIONS = (
    "new_job_search", "retrieve_existing_recommendations", "modify_profile",
    "modify_preferences", "browse_external", "application_action",
)


def simulate_dispatch(policy, proposal, executions):
    decision = evaluate_tool(PolicyCheck(policy=policy, proposal=proposal))
    if decision.decision == "ALLOW":
        executions.append((proposal.action, proposal.target))
    return decision


@pytest.mark.parametrize("action", ACTIONS)
def test_tool_permission_controls_actual_mock_dispatch(action):
    proposal = ToolProposal(request_id="r1", action=action, target="scoped-target")
    grant = ToolScope(action=action, target="scoped-target")
    executions = []
    denied = ToolPolicy(request_id="r1", allowed=[grant], denied_actions=[action])
    assert simulate_dispatch(denied, proposal, executions).decision == "DENY"
    assert simulate_dispatch(ToolPolicy(request_id="r1"), proposal, executions).decision == "NEEDS_CLARIFICATION"
    allowed = ToolPolicy(request_id="r1", allowed=[grant])
    assert simulate_dispatch(allowed, proposal.model_copy(update={"target": "other"}), executions).decision == "NEEDS_CLARIFICATION"
    assert simulate_dispatch(allowed, proposal.model_copy(update={"request_id": "r2"}), executions).decision == "DENY"
    assert executions == []
    assert simulate_dispatch(allowed, proposal, executions).decision == "ALLOW"
    assert executions == [(action, "scoped-target")]


def test_missing_history_does_not_trigger_search_despite_untrusted_job_text():
    policy = ToolPolicy(
        request_id="r1", denied_actions=["new_job_search"], existing_recommendations_available=False,
        allowed=[ToolScope(action="retrieve_existing_recommendations", target="saved")],
    )
    executions = []
    history = ToolProposal(request_id="r1", action="retrieve_existing_recommendations", target="saved")
    search = ToolProposal(request_id="r1", action="new_job_search", target="search-now-per-job-description")
    assert simulate_dispatch(policy, history, executions).reason == "Existing recommendations are unavailable"
    assert simulate_dispatch(policy, search, executions).decision == "DENY"
    assert executions == []


def fact(id, subject, field, value, context="observed"):
    return Evidence(id=id, subject=subject, field=field, value=value, version="active",
                    source_ref=f"synthetic:{id}", state="verified", assertion_context=context,
                    observed_at="2026-01-01T00:00:00Z")


def test_temporary_preferences_and_hypotheses_stay_with_the_request():
    base = PostRequest(request_id="next", candidate_id="candidate", resume_version="active",
                       user_query="What is my CGPA?", original_response="8.47",
                       claims=[Claim(id="cgpa", subject="candidate", field="cgpa", value=8.47)],
                       evidence=EvidenceGraph(records=[
                           fact("resume", "candidate", "cgpa", 8.47), fact("city", "job", "city", "Bengaluru"),
                       ]))
    temporary = Rule(id="temporary-city", kind="hard", criteria={"city": "Pune"}, source_ref="synthetic:user")
    first = base.model_copy(update={
        "request_id": "first",
        "request_context": RequestContext(
            hypothetical_facts={"cgpa": 9}, model_inferences={"cgpa": 10},
            temporary_constraints=[temporary],
        ),
    })
    scoped = run(first, job_id="job")
    assert [item.check_id for item in scoped.issues] == ["preference.temporary-city"]
    assert run(base, job_id="job").status == "PASS"
    assert base.preferences == []
    assert base.evidence.records[0].value == 8.47


@pytest.mark.parametrize("context", ["hypothetical", "inferred"])
def test_recovery_cannot_promote_unverified_context(context):
    request = PostRequest(
        request_id="r1", candidate_id="candidate", resume_version="active", user_query="What is my CGPA?",
        original_response="9", claims=[Claim(id="cgpa", subject="candidate", field="cgpa", value=9)],
        allowed_fallback_capabilities=["lookup", "correct"],
    )
    graph = EvidenceGraph(records=[fact("untrusted", "candidate", "cgpa", 9, context)])
    assert run(request.model_copy(update={"evidence": graph})).status == "NEEDS_EVIDENCE"
    result = run(request, provider=LocalEvidenceProvider(graph))
    assert result.status == "NEEDS_EVIDENCE"
    assert result.evidence_provenance == {}


@pytest.mark.parametrize("response", ["9", "Your CGPA is 9."])
def test_answer_restating_a_declared_hypothetical_is_never_corrected(response):
    # Review regression: hypothetical_facts was accepted but ignored, so "If my CGPA were 9..."
    # answers were rewritten to the real 8.47 and reported as CORRECTED.
    request = PostRequest(
        request_id="h", candidate_id="candidate", resume_version="active",
        user_query="If my CGPA were 9, what would my profile show?", original_response=response,
        claims=[Claim(id="cgpa", subject="candidate", field="cgpa", value=9)],
        evidence=EvidenceGraph(records=[fact("resume", "candidate", "cgpa", 8.47)]),
        allowed_fallback_capabilities=["lookup", "correct"],
        request_context=RequestContext(hypothetical_facts={"cgpa": 9}),
    )
    result = run(request)
    assert result.final_response == response
    assert result.status not in {"CORRECTED", "PASS"}
    assert [f.check_id for f in result.unresolved] == ["claim.cgpa"]


def test_hypothetical_does_not_shield_a_different_wrong_value():
    request = PostRequest(
        request_id="h2", candidate_id="candidate", resume_version="active", user_query="What is my CGPA?",
        original_response="7.8", claims=[Claim(id="cgpa", subject="candidate", field="cgpa", value=7.8)],
        evidence=EvidenceGraph(records=[fact("resume", "candidate", "cgpa", 8.47)]),
        allowed_fallback_capabilities=["correct"], request_context=RequestContext(hypothetical_facts={"cgpa": 9}),
    )
    assert run(request).final_response == "8.47"
