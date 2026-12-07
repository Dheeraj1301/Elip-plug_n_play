"""Audit host-stated fit reasons against versioned candidate and job facts."""

import math
from typing import Literal

from pydantic import Field, model_validator

from .contracts import Contract, Evidence, EvidenceGraph
from .validators import _equal


class FitReason(Contract):
    id: str = Field(min_length=1)
    field: str = Field(min_length=1)
    operator: Literal["equals", "minimum", "one_of"]
    candidate_evidence_id: str | None = None
    job_evidence_id: str | None = None


class FitAuditRequest(Contract):
    schema_version: Literal["1.0"] = "1.0"
    candidate_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    resume_version: str = Field(min_length=1)
    job_version: str = Field(min_length=1)
    reasons: list[FitReason] = Field(min_length=1, max_length=50)
    evidence: EvidenceGraph

    @model_validator(mode="after")
    def validate_scope(self):
        if self.candidate_id == self.job_id:
            raise ValueError("candidate and job must have distinct IDs")
        if len({reason.id for reason in self.reasons}) != len(self.reasons):
            raise ValueError("reason IDs must be unique")
        return self


class FitFinding(Contract):
    reason_id: str
    status: Literal["supported", "contradicted", "unknown"]
    detail: str
    evidence_provenance: dict[str, str] = Field(default_factory=dict)


class FitAuditResult(Contract):
    schema_version: Literal["1.0"] = "1.0"
    findings: list[FitFinding]


def _bound_fact(index, cited_id, subject, field, version) -> Evidence | None:
    records = index.get((subject, field, version), [])
    if any(record.state == "conflicting" for record in records):
        return None
    verified = [record for record in records if record.state == "verified" and record.value is not None]
    cited = next((record for record in verified if record.id == cited_id), None)
    if cited is None:
        return None
    if any(record.id != cited.id and not _equal(record.value, cited.value, field) for record in verified):
        return None
    return cited


def _condition(operator, field, candidate, requirement) -> bool | None:
    if isinstance(candidate, (dict, list)):
        return None
    if operator == "minimum":
        if any(type(value) not in (int, float) or
               (isinstance(value, float) and not math.isfinite(value))
               for value in (candidate, requirement)):
            return None
        return candidate >= requirement
    if operator == "one_of":
        if not isinstance(requirement, list) or not requirement or any(
            option is None or isinstance(option, (dict, list)) for option in requirement
        ):
            return None
        return any(_equal(candidate, option, field) for option in requirement)
    if isinstance(requirement, (dict, list)):
        return None
    return _equal(candidate, requirement, field)


def audit_fit(request: FitAuditRequest) -> FitAuditResult:
    index: dict[tuple[str, str, str], list[Evidence]] = {}
    for record in request.evidence.records:
        if record.assertion_context != "observed":
            continue
        index.setdefault((record.subject, record.field, record.version), []).append(record)
    findings = []
    for reason in request.reasons:
        candidate = _bound_fact(index, reason.candidate_evidence_id, request.candidate_id,
                                reason.field, request.resume_version)
        job = _bound_fact(index, reason.job_evidence_id, request.job_id, reason.field, request.job_version)
        provenance = {record.id: record.source_ref for record in (candidate, job) if record is not None}
        if candidate is None or job is None:
            status, detail = "unknown", "Required candidate or job evidence could not be bound"
        else:
            condition = _condition(reason.operator, reason.field, candidate.value, job.value)
            if condition is None:
                status, detail = "unknown", "Evidence values do not support the requested comparison"
            elif condition:
                status, detail = "supported", "Candidate evidence satisfies the cited job requirement"
            else:
                status, detail = "contradicted", "Candidate evidence does not satisfy the cited job requirement"
        findings.append(FitFinding(reason_id=reason.id, status=status, detail=detail,
                                   evidence_provenance=provenance))
    return FitAuditResult(findings=findings)
