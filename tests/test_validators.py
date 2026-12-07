from carl.contracts import Claim, Evidence, EvidenceGraph, PostRequest, Rule
from carl.validators import validate


def record(id, subject, field, value, version="v2"):
    return Evidence(id=id, subject=subject, field=field, value=value, version=version,
                    source_ref=f"synthetic:{id}", observed_at="2026-01-01T00:00:00Z", state="verified")


def request(*, claims=(), records=(), rules=()):
    return PostRequest(request_id="synthetic", candidate_id="candidate", resume_version="v2",
                       user_query="Check this response", original_response="Original response.",
                       claims=list(claims), preferences=list(rules), evidence=EvidenceGraph(records=list(records)))


def test_active_resume_passes_without_intervention():
    claim = Claim(id="a", subject="candidate", field="cgpa", value=8.47)
    result = validate(request(claims=[claim], records=[
        record("current", "candidate", "cgpa", 8.47),
        record("older", "candidate", "cgpa", 7.8, "v1"),
    ]))
    assert result.status == "PASS"
    assert result.final_response == result.original_response
    assert result.llm_calls == 0


def test_metadata_contradiction_and_missing_skill_are_distinct():
    claims = [Claim(id="location", subject="job", field="location", value="Bengaluru"),
              Claim(id="skill", subject="candidate", field="git", value=False)]
    result = validate(request(claims=claims, records=[record("card", "job", "location", "Gurugram")]))
    assert [f.check_id for f in result.issues] == ["claim.location"]
    assert result.evidence_provenance == {"card": "synthetic:card"}
    assert result.unresolved[-1].missing_evidence_keys == ["candidate.git"]


def test_exception_requires_evidence_and_mandatory_unknown_blocks_eligibility():
    rules = [
        Rule(id="location", kind="exception", criteria={"when": {"city": "Gurugram"},
             "requires": {"production_agents": True}}, source_ref="synthetic:consent"),
        Rule(id="degree", kind="mandatory", criteria={"degree": "BTech"}, source_ref="synthetic:jd"),
    ]
    claim = Claim(id="eligible", subject="job", field="eligible", value=True)
    case = request(claims=[claim], rules=rules, records=[record("job-city", "job", "city", "Gurugram")])
    result = validate(case, job_id="job")
    assert result.status == "NEEDS_EVIDENCE"
    assert {f.check_id for f in result.unresolved} == {"preference.location", "eligibility.degree", "claim.eligible"}


def test_conflicting_verified_sources_do_not_produce_a_pass():
    claim = Claim(id="a", subject="candidate", field="cgpa", value=8.47)
    result = validate(request(claims=[claim], records=[
        record("first", "candidate", "cgpa", 8.47), record("second", "candidate", "cgpa", 7.8)
    ]))
    assert result.status == "NEEDS_EVIDENCE"
    assert result.unresolved[0].evidence_ids == ["first", "second"]
