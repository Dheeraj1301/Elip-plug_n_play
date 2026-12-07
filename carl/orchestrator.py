"""One bounded pass through validation, evidence recovery and correction."""

from time import perf_counter

from .adapters import extract_standalone_candidate_claim, numeric_sentence_span

from .contracts import EvidenceGraph, PostRequest, PostResult
from .recovery import EvidenceKey, EvidenceProvider, recover
from .validators import _resolvable, validate


def _lookup_keys(request: PostRequest, result: PostResult, job_id: str | None):
    subjects = {claim.subject for claim in request.claims}
    subjects.update(subject for subject in (request.candidate_id, job_id) if subject)
    keys = []
    for finding in result.unresolved:
        for missing in finding.missing_evidence_keys:
            matches = [subject for subject in subjects if missing.startswith(subject + ".")]
            if len(matches) == 1:
                subject = matches[0]
                version = request.resume_version if subject == request.candidate_id else None
                keys.append(EvidenceKey(subject, missing[len(subject) + 1:], version))
    return keys


def _merge(existing: EvidenceGraph, recovered: EvidenceGraph) -> EvidenceGraph:
    records = {record.id: record for record in existing.records}
    for record in recovered.records:
        if record.assertion_context != "observed":
            continue
        if record.id in records and records[record.id] != record:
            raise ValueError("recovered evidence conflicts with an existing record ID")
        records[record.id] = record
    links = {(link.source, link.target, link.relation): link
             for link in existing.links + recovered.links
             if link.source in records and link.target in records}
    return EvidenceGraph(records=list(records.values()), links=list(links.values()))


def _scalar_correction(request: PostRequest, result: PostResult):
    # Free prose may contain conclusions that depend on the wrong value.
    # Rewrite only an independent claim in a bare answer or supported sentence.
    if request.applicable_rules() or len(request.claims) != 1 or len(result.issues) != 1:
        return None
    claim = request.claims[0]
    issue = result.issues[0]
    if (claim.depends_on or type(claim.value) not in (int, float)
            or issue.check_id != f"claim.{claim.id}"):
        return None
    answer = request.original_response
    if answer.strip() == str(claim.value):
        start = len(answer) - len(answer.lstrip())
        end = start + len(str(claim.value))
    else:
        if claim.subject != request.candidate_id:
            return None
        span = numeric_sentence_span(claim.field, answer)
        if span is None:
            return None
        start, end = span
        if float(answer[start:end]) != claim.value:
            return None
    records = _resolvable([record for record in request.evidence.records if record.id in issue.evidence_ids])
    if not records or type(records[0].value) not in (int, float):
        return None
    value = records[0].value
    # Keep the answer's number style: 2026.0 evidence must not print as "2026.0" in place of "2025".
    text = str(int(value)) if isinstance(value, float) and value.is_integer() and "." not in answer[start:end] else str(value)
    return request.model_copy(update={
        "original_response": answer[:start] + text + answer[end:],
        "claims": [claim.model_copy(update={"value": value})],
    })


def run(
    request: PostRequest, *, job_id: str | None = None, provider: EvidenceProvider | None = None,
) -> PostResult:
    """Validate first, then permit at most one correction and one recovery batch."""
    start = perf_counter()
    extracted = extract_standalone_candidate_claim(request)
    working = request.model_copy(update={"claims": [extracted]}) if extracted else request
    result = validate(working, job_id=job_id)
    path = ["deterministic_validation"]
    elapsed_ms = lambda: (perf_counter() - start) * 1000

    def finish(current: PostResult, state: str, **changes):
        # Revalidate so every returned result satisfies the status invariants.
        return PostResult.model_validate({
            **current.model_dump(),
            "original_response": request.original_response,
            "fallback_path": [*path, state],
            "execution_duration_ms": elapsed_ms(),
            **changes,
        })

    def try_correction():
        if "correct" not in request.allowed_fallback_capabilities or elapsed_ms() >= request.budget.timeout_ms:
            return None
        return _scalar_correction(working, result)

    if result.status == "PASS":
        return finish(result, "pass_through")

    corrected = try_correction()
    keys = _lookup_keys(working, result, job_id)
    if (corrected is None and keys and provider is not None
            and "lookup" in request.allowed_fallback_capabilities and elapsed_ms() < request.budget.timeout_ms):
        path.append("targeted_recovery")
        try:
            batch = recover(keys, provider)
            if elapsed_ms() >= request.budget.timeout_ms:
                return finish(result, "timeout")
            working = working.model_copy(update={"evidence": _merge(working.evidence, batch.evidence)})
        except (OSError, ValueError):
            return finish(result, "recovery_failed")
        path.append("revalidation")
        result = validate(working, job_id=job_id)
        if result.status == "PASS":
            return finish(result, "pass_through")
        corrected = try_correction()

    if corrected is not None:
        path.extend(["deterministic_correction", "revalidation"])
        checked = validate(corrected, job_id=job_id)
        if checked.status == "PASS":
            return finish(
                checked, "corrected", status="CORRECTED", issues=result.issues,
                evidence_provenance=result.evidence_provenance,
                corrective_actions=["Replaced the independent numeric value with verified evidence"],
            )

    return finish(result, "timeout" if elapsed_ms() >= request.budget.timeout_ms else "safe_termination")
