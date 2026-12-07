"""Optional decision gate for host-proposed actions."""

from typing import Literal

from pydantic import Field

from .contracts import Contract

Action = Literal[
    "new_job_search", "retrieve_existing_recommendations", "modify_profile",
    "modify_preferences", "browse_external", "application_action",
]


class ToolScope(Contract):
    action: Action
    target: str = Field(min_length=1)


class ToolProposal(ToolScope):
    request_id: str = Field(min_length=1)


class ToolPolicy(Contract):
    request_id: str = Field(min_length=1)
    allowed: list[ToolScope] = Field(default_factory=list)
    denied_actions: list[Action] = Field(default_factory=list)
    existing_recommendations_available: bool | None = None


class PolicyCheck(Contract):
    policy: ToolPolicy
    proposal: ToolProposal


class PolicyDecision(Contract):
    decision: Literal["ALLOW", "DENY", "NEEDS_CLARIFICATION"]
    reason: str


def evaluate_tool(check: PolicyCheck) -> PolicyDecision:
    """Evaluate one proposed action without calling the underlying tool."""
    policy, proposal = check.policy, check.proposal
    if proposal.request_id != policy.request_id:
        return PolicyDecision(decision="DENY", reason="The proposal belongs to a different request")
    if proposal.action in policy.denied_actions:
        return PolicyDecision(decision="DENY", reason="The action is explicitly prohibited")
    if not any(scope.action == proposal.action and scope.target == proposal.target for scope in policy.allowed):
        return PolicyDecision(decision="NEEDS_CLARIFICATION", reason="No permission covers this action and target")
    if proposal.action == "retrieve_existing_recommendations" and policy.existing_recommendations_available is False:
        return PolicyDecision(decision="DENY", reason="Existing recommendations are unavailable")
    return PolicyDecision(decision="ALLOW", reason="The action and target are authorized for this request")
