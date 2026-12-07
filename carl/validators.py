"""Deterministic checks for structured claims and explicitly supplied rules."""

import math
import re
from collections import defaultdict
from time import perf_counter
from typing import Literal

from .contracts import Evidence, Finding, PostRequest, PostResult, Rule

Truth = Literal["satisfied", "violated", "unknown"]
CITY_ALIASES = {"bangalore": "bengaluru", "gurgaon": "gurugram"}
_CGPA_TEN_SCALE = re.compile(r"(10(?:\.0+)?|[0-9](?:\.[0-9]+)?)\s*/\s*10(?:\.0+)?")


def _equal(left, right, field=None):
    # JSON booleans must never compare equal to numeric evidence.
    if field == "cgpa":
        left, right = _cgpa_value(left), _cgpa_value(right)
    if isinstance(left, str) and isinstance(right, str):
        left, right = left.strip().casefold(), right.strip().casefold()
        if field in {"city", "location"}:
            return CITY_ALIASES.get(left, left) == CITY_ALIASES.get(right, right)
        return left == right
    if isinstance(left, (list, dict)) or isinstance(right, (list, dict)):
        return False  # The initial predicates support scalar values only.
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    if isinstance(left, str) != isinstance(right, str):
        # Structured evidence may store 8.47 while an extracted claim says "8.47".
        left, right = _number(left), _number(right)
        return left is not None and left == right
    return left == right


def _cgpa_value(value):
    if isinstance(value, str):
        match = _CGPA_TEN_SCALE.fullmatch(value.strip())
        if match:
            return float(match[1])
    return value


def _number(value):
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            return None
        return number if math.isfinite(number) else None
    return None


def _resolvable(records):
    if any(record.state == "conflicting" for record in records):
        return []
    verified = [record for record in records if record.state == "verified"
                and record.value is not None and not isinstance(record.value, (list, dict))]
    if verified and all(_equal(record.value, verified[0].value, record.field) for record in verified):
        return verified
    return []


def _predicates(criteria, subject, index):
    """Conjunctive scalar predicates with three-valued logic."""
    if not criteria:
        return "unknown", [], []
    ids, missing = [], []
    mismatch = False
    for field, expected in sorted(criteria.items()):
        records = index.get((subject, field), [])
        ids.extend(record.id for record in records)
        resolved = _resolvable(records)
        if not resolved or expected is None or isinstance(expected, (list, dict)):
            missing.append(f"{subject}.{field}")
        elif not _equal(resolved[0].value, expected, field):
            mismatch = True
    return ("violated" if mismatch else "unknown" if missing else "satisfied"), ids, missing


def _rule(rule: Rule, candidate, job, index):
    criteria = rule.criteria
    if rule.kind == "exception":
        trigger, requires = criteria.get("when"), criteria.get("requires")
        if not isinstance(trigger, dict) or not isinstance(requires, dict):
            return "unknown", [], []
        state, ids, missing = _predicates(trigger, job, index)
        if state != "satisfied":
            return ("satisfied" if state == "violated" else "unknown"), ids, missing
        outcome, extra_ids, extra_missing = _predicates(requires, job, index)
        return outcome, ids + extra_ids, missing + extra_missing
    subject = candidate if rule.kind == "mandatory" else job
    if subject is None:
        return "unknown", [], ["candidate_id"]
    state, ids, missing = _predicates(criteria, subject, index)
    if rule.kind == "exclusion" and state != "unknown":
        state = "violated" if state == "satisfied" else "satisfied"
    return state, ids, missing


def validate(request: PostRequest, *, job_id: str | None = None) -> PostResult:
    """Check supplied evidence and keep the response text available for review."""
    start = perf_counter()
    index: dict[tuple[str, str], list[Evidence]] = defaultdict(list)
    for record in request.evidence.records:
        if record.assertion_context != "observed":
            continue
        if record.subject == request.candidate_id and request.resume_version is not None:
            if record.version != request.resume_version:
                continue
        index[record.subject, record.field].append(record)

    checks, issues, unresolved = [], [], []
    coverage = request.result_coverage
    if coverage is not None:
        observed = coverage.displayed_item_types
        expected_type = "application" if coverage.intent == "application_history" else "recommendation"
        if coverage.requested_count is not None:
            check = "output.result_count"
            checks.append(check)
            if observed is None:
                unresolved.append(Finding(check_id=check, reason="The complete displayed result list is unavailable"))
            elif observed.count(expected_type) != coverage.requested_count:
                issues.append(Finding(check_id=check, reason="The displayed count differs from the requested count"))
        if coverage.intent == "application_history":
            check = "output.application_history"
            checks.append(check)
            if observed is None:
                unresolved.append(Finding(check_id=check, reason="The complete displayed result list is unavailable"))
            elif "recommendation" in observed:
                issues.append(Finding(check_id=check, reason="The application history contains job recommendations"))

    mandatory: list[Truth] = []
    rules = request.applicable_rules()
    permitted_preference_fields: set[frozenset[str]] = set()
    if job_id is not None:
        for rule in rules:
            if rule.kind != "exception":
                continue
            trigger, requirements = rule.criteria.get("when"), rule.criteria.get("requires")
            if (isinstance(trigger, dict) and isinstance(requirements, dict)
                    and _predicates(trigger, job_id, index)[0] == "satisfied"
                    and _predicates(requirements, job_id, index)[0] == "satisfied"):
                permitted_preference_fields.add(frozenset(trigger))
    for rule in rules:
        check_id = f"{'eligibility' if rule.kind == 'mandatory' else 'preference'}.{rule.id}"
        checks.append(check_id)
        if job_id is None and rule.kind != "mandatory":
            state, ids, missing = "unknown", [], ["job_id"]
        else:
            state, ids, missing = _rule(rule, request.candidate_id, job_id, index)
        if rule.kind == "mandatory":
            mandatory.append(state)
        if state == "unknown":
            unresolved.append(Finding(check_id=check_id, reason="Rule cannot be verified", evidence_ids=ids, missing_evidence_keys=missing))
        elif state == "violated" and not (
            rule.kind == "soft" and frozenset(rule.criteria) in permitted_preference_fields
        ):
            issues.append(Finding(check_id=check_id, reason="Soft preference differs" if rule.kind == "soft" else "Rule violated", evidence_ids=ids))

    hypotheticals = request.request_context.hypothetical_facts
    for claim in request.claims:
        check_id = f"claim.{claim.id}"
        checks.append(check_id)
        if (claim.subject == request.candidate_id and claim.field in hypotheticals
                and _equal(hypotheticals[claim.field], claim.value, claim.field)):
            # The answer restates the user's hypothetical; it is neither verified nor wrong.
            unresolved.append(Finding(check_id=check_id, reason="Claim restates a request hypothetical, not a verified fact"))
            continue
        if claim.field == "eligible" and claim.value is True:
            relevant = [f for f in issues + unresolved if f.check_id.startswith("eligibility.")]
            finding = Finding(check_id=check_id, reason="Eligibility assertion lacks support",
                              evidence_ids=sorted({i for f in relevant for i in f.evidence_ids}),
                              missing_evidence_keys=sorted({k for f in relevant for k in f.missing_evidence_keys}))
            if claim.subject == job_id and "violated" in mandatory:
                issues.append(finding)
            elif claim.subject != job_id or not mandatory or "unknown" in mandatory:
                unresolved.append(finding)
            continue
        records = index.get((claim.subject, claim.field), [])
        resolved = _resolvable(records)
        ids = [record.id for record in records]
        if not resolved or claim.value is None or isinstance(claim.value, (list, dict)):
            unresolved.append(Finding(check_id=check_id, reason="Evidence missing, outdated, conflicting or unsupported",
                                      evidence_ids=ids, missing_evidence_keys=[f"{claim.subject}.{claim.field}"]))
        elif not _equal(resolved[0].value, claim.value, claim.field):
            issues.append(Finding(check_id=check_id, reason="Claim contradicts verified evidence",
                                  evidence_ids=[record.id for record in resolved]))

    if not checks:
        unresolved.append(Finding(check_id="coverage", reason="No structured claims or rules supplied"))
    flagged = {f.check_id for f in issues + unresolved}
    if issues:
        status = "PARTIALLY_VERIFIED"
    elif unresolved:
        status = "PARTIALLY_VERIFIED" if set(checks) - flagged else "NEEDS_EVIDENCE"
    else:
        status = "PASS"
    cited = {i for finding in issues + unresolved for i in finding.evidence_ids}
    return PostResult(
        request_id=request.request_id, original_response=request.original_response,
        final_response=request.original_response, status=status, checks_performed=checks,
        issues=issues, unresolved=issues + unresolved, fallback_path=["deterministic_validation"],
        evidence_provenance={record.id: record.source_ref for record in request.evidence.records if record.id in cited},
        estimated_api_cost_usd=0, execution_duration_ms=(perf_counter() - start) * 1000,
    )
