import json
from pathlib import Path

import pytest

from carl.fit_audit import FitAuditRequest, audit_fit

ROOT = Path(__file__).parents[1]


def body():
    return json.loads((ROOT / "evaluation/fit_audit_request.json").read_text(encoding="utf-8"))


def test_fit_audit_shows_all_three_evidence_outcomes():
    result = audit_fit(FitAuditRequest.model_validate(body()))
    assert [item.status for item in result.findings] == ["supported", "contradicted", "unknown"]
    assert set(result.findings[0].evidence_provenance) == {"resume-graduation", "job-batches"}


@pytest.mark.parametrize("problem", ["wrong-subject", "wrong-field", "stale-version", "conflict"])
def test_unbound_citation_cannot_support_a_reason(problem):
    request = body()
    record = request["evidence"]["records"][0]
    if problem == "wrong-subject":
        record["subject"] = "another-candidate"
    elif problem == "wrong-field":
        record["field"] = "birth_year"
    elif problem == "stale-version":
        record["version"] = "old"
    else:
        request["evidence"]["records"].append(dict(record, id="conflicting-year", value=2026))
    assert audit_fit(FitAuditRequest.model_validate(request)).findings[0].status == "unknown"



def test_same_value_in_another_type_is_not_a_conflict():
    request = body()
    record = request["evidence"]["records"][0]
    request["evidence"]["records"].append(dict(record, id="same-year-as-text", value=str(record["value"])))
    assert audit_fit(FitAuditRequest.model_validate(request)).findings[0].status == "supported"

def test_http_contracts_and_sanitized_validation_error():
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from carl.api import app

    client = TestClient(app)
    fit = client.post("/v1/audit-fit", json=body())
    assert fit.status_code == 200
    assert fit.json()["findings"][1]["status"] == "contradicted"
    demo = json.loads((ROOT / "evaluation/demo_request.json").read_text(encoding="utf-8"))
    validated = client.post("/v1/validate", json=demo)
    assert validated.status_code == 200
    assert validated.json()["final_response"] == "8.47"
    policy = client.post("/v1/policy/evaluate", json={
        "policy": {"request_id": "demo", "denied_actions": ["new_job_search"]},
        "proposal": {"request_id": "demo", "action": "new_job_search", "target": "job-query"},
    })
    assert policy.status_code == 200
    assert policy.json()["decision"] == "DENY"
    invalid = client.post("/v1/preprocess", json={"user_query": {"private": "redact this"}})
    assert invalid.status_code == 422
    assert invalid.json() == {"detail": "Invalid CARL request"}
