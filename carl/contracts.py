"""Versioned boundary and evidence graph contracts."""

from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, JsonValue, model_validator


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Evidence(Contract):
    id: str
    subject: str
    field: str
    value: JsonValue
    version: str
    source_ref: str
    observed_at: AwareDatetime
    state: Literal["verified", "outdated", "conflicting", "unknown"]
    assertion_context: Literal["observed", "hypothetical", "inferred"] = "observed"


class EvidenceLink(Contract):
    source: str
    target: str
    relation: Literal["supports", "contradicts", "supersedes", "derived_from"]


class EvidenceGraph(Contract):
    records: list[Evidence] = Field(default_factory=list)
    links: list[EvidenceLink] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_references(self):
        ids = {record.id for record in self.records}
        if len(ids) != len(self.records):
            raise ValueError("evidence IDs must be unique")
        supersedes: dict[str, list[str]] = {}
        for link in self.links:
            if link.source not in ids or link.target not in ids:
                raise ValueError("evidence links must reference existing records")
            if link.source == link.target:
                raise ValueError("evidence links must not reference themselves")
            if link.relation == "supersedes":
                supersedes.setdefault(link.source, []).append(link.target)
        _reject_cycles(supersedes)
        return self


def _reject_cycles(edges: dict[str, list[str]]) -> None:
    done: set[str] = set()
    for start in edges:
        path: set[str] = set()
        stack = [(start, iter(edges.get(start, [])))]
        path.add(start)
        while stack:
            node, children = stack[-1]
            child = next(children, None)
            if child is None:
                stack.pop()
                path.discard(node)
                done.add(node)
            elif child in path:
                raise ValueError("supersedes links must not form a cycle")
            elif child not in done:
                path.add(child)
                stack.append((child, iter(edges.get(child, []))))



def _require_unique(kind: str, ids: list[str]) -> None:
    # Check IDs become output check IDs; duplicates make findings ambiguous.
    if len(set(ids)) != len(ids):
        raise ValueError(f"{kind} IDs must be unique")


class Budget(Contract):
    timeout_ms: int = Field(default=1000, gt=0)
    max_correction_calls: int = Field(default=0, ge=0, le=1)
    max_review_calls: int = Field(default=0, ge=0, le=1)
    max_api_cost_usd: float = Field(default=0, ge=0, allow_inf_nan=False)


class Claim(Contract):
    id: str
    subject: str
    field: str
    value: JsonValue
    depends_on: list[str] = Field(default_factory=list)


class Rule(Contract):
    id: str
    kind: Literal["hard", "soft", "exception", "exclusion", "mandatory"]
    criteria: dict[str, JsonValue]
    source_ref: str


class RequestContext(Contract):
    """Ephemeral facts and constraints supplied for one request."""

    hypothetical_facts: dict[str, JsonValue] = Field(default_factory=dict)
    model_inferences: dict[str, JsonValue] = Field(default_factory=dict)
    temporary_constraints: list[Rule] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_temporary_constraints(self):
        if any(rule.kind == "mandatory" for rule in self.temporary_constraints):
            raise ValueError("mandatory job requirements belong in host evidence and rules")
        return self


class PreRequest(Contract):
    schema_version: Literal["1.0"] = "1.0"
    request_id: str = Field(min_length=1)
    user_query: str
    candidate_id: str | None = None
    resume_version: str | None = None
    evidence: EvidenceGraph = Field(default_factory=EvidenceGraph)
    preferences: list[Rule] = Field(default_factory=list)
    job_metadata: dict[str, JsonValue] | None = None
    job_description: str | None = None
    evidence_references: list[str] = Field(default_factory=list)
    application_records: list[dict[str, JsonValue]] = Field(default_factory=list)
    allowed_fallback_capabilities: list[Literal["lookup", "correct", "review"]] = Field(default_factory=list)
    budget: Budget = Field(default_factory=Budget)
    external_model_consent: bool = False
    request_context: RequestContext = Field(default_factory=RequestContext)

    def applicable_rules(self) -> list[Rule]:
        return self.preferences + self.request_context.temporary_constraints

    @model_validator(mode="after")
    def validate_unique_rule_ids(self):
        _require_unique("rule", [rule.id for rule in self.applicable_rules()])
        return self


class PreResult(Contract):
    schema_version: Literal["1.0"] = "1.0"
    request_id: str
    normalized_query: str
    applicable_checks: list[str]
    required_evidence_keys: list[str]
    ambiguities: list[str] = Field(default_factory=list)
    applicable_constraints: list[Rule] = Field(default_factory=list)


class ResultCoverage(Contract):
    """Explicit host intent and the complete displayed item types, when available."""

    intent: Literal["recommendations", "application_history"]
    requested_count: int | None = Field(default=None, ge=0)
    displayed_item_types: list[Literal["recommendation", "application", "other"]] | None = None


class PostRequest(PreRequest):
    original_response: str
    claims: list[Claim] = Field(default_factory=list)
    result_coverage: ResultCoverage | None = None

    @model_validator(mode="after")
    def validate_unique_claim_ids(self):
        _require_unique("claim", [claim.id for claim in self.claims])
        return self


class Finding(Contract):
    check_id: str
    reason: str
    evidence_ids: list[str] = Field(default_factory=list)
    missing_evidence_keys: list[str] = Field(default_factory=list)


class TokenUsage(Contract):
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)


class PostResult(Contract):
    schema_version: Literal["1.0"] = "1.0"
    request_id: str
    original_response: str
    final_response: str
    status: Literal["PASS", "CORRECTED", "PARTIALLY_VERIFIED", "NEEDS_EVIDENCE", "NEEDS_CLARIFICATION", "FAILED"]
    checks_performed: list[str]
    issues: list[Finding] = Field(default_factory=list)
    unresolved: list[Finding] = Field(default_factory=list)
    corrective_actions: list[str] = Field(default_factory=list)
    fallback_path: list[str] = Field(default_factory=list)
    evidence_provenance: dict[str, str] = Field(default_factory=dict)
    llm_calls: int = Field(default=0, ge=0)
    token_usage: TokenUsage | None = None
    estimated_api_cost_usd: float | None = Field(default=None, ge=0)
    execution_duration_ms: float = Field(ge=0)

    @model_validator(mode="after")
    def validate_status_consistency(self):
        if self.status == "PASS":
            if self.final_response != self.original_response:
                raise ValueError("PASS must preserve the original response")
            if self.issues or self.unresolved:
                raise ValueError("PASS must not carry issues or unresolved findings")
        if self.status == "CORRECTED":
            if self.final_response == self.original_response:
                raise ValueError("CORRECTED requires a changed final response")
            if not self.corrective_actions:
                raise ValueError("CORRECTED requires at least one corrective action")
        return self
