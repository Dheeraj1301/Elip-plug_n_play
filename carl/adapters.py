"""Advisory preprocessing and narrowly scoped standalone claim extraction."""

import re

from .contracts import Claim, PostRequest, PreRequest, PreResult

_CGPA = re.compile(
    r"(?:(?:Your|The candidate's) CGPA is|CGPA:)\s*([0-9]{1,2}(?:\.[0-9]{1,4})?)\.?",
    re.IGNORECASE | re.ASCII,
)
_GRADUATION = re.compile(
    r"(?:You graduate in|You are expected to graduate in|The candidate graduates in|Graduation year:)\s*((?:19|20|21)[0-9]{2})\.?",
    re.IGNORECASE | re.ASCII,
)
_NUMERIC_SENTENCES = {"cgpa": (_CGPA, float), "graduation_year": (_GRADUATION, int)}


def numeric_sentence_span(field: str, answer: str) -> tuple[int, int] | None:
    """Locate a number only when the entire answer matches a supported sentence."""
    spec = _NUMERIC_SENTENCES.get(field)
    if spec is None or len(answer) > 160:
        return None
    stripped = answer.strip()
    match = spec[0].fullmatch(stripped)
    if match is None:
        return None
    offset = len(answer) - len(answer.lstrip())
    return match.start(1) + offset, match.end(1) + offset


def preprocess(request: PreRequest) -> PreResult:
    """Normalize whitespace and describe checks supported by explicit rules."""
    checks, keys, ambiguities = [], set(), []
    query = " ".join(request.user_query.split())
    if not query:
        ambiguities.append("The request has no query text")
    for rule in request.applicable_rules():
        prefix = "eligibility" if rule.kind == "mandatory" else "preference"
        checks.append(f"{prefix}.{rule.id}")
        if rule.kind == "mandatory":
            if request.candidate_id is None:
                ambiguities.append(f"Rule {rule.id} requires a candidate ID")
            else:
                keys.update(f"{request.candidate_id}.{field}" for field in rule.criteria)
        elif rule.kind == "exception":
            if any(not isinstance(rule.criteria.get(key), dict) or not rule.criteria[key]
                   for key in ("when", "requires")):
                ambiguities.append(f"Rule {rule.id} requires explicit trigger and qualification predicates")
    return PreResult(
        request_id=request.request_id, normalized_query=query, applicable_checks=checks,
        required_evidence_keys=sorted(keys), ambiguities=ambiguities,
        applicable_constraints=request.applicable_rules(),
    )


def extract_standalone_candidate_claim(request: PostRequest) -> Claim | None:
    """Extract a supported whole-answer claim when the host supplied no claims."""
    if request.claims or request.candidate_id is None or len(request.original_response) > 160:
        return None
    for field, (_, parse) in _NUMERIC_SENTENCES.items():
        span = numeric_sentence_span(field, request.original_response)
        if span:
            start, end = span
            return Claim(id=field, subject=request.candidate_id, field=field,
                         value=parse(request.original_response[start:end]))
    return None
