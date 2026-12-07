# Integrate CARL at the response boundary

CARL checks facts and reasons supplied by a host against scoped evidence. Start with a shadow call after the host drafts its response and before it displays or stores any correction.

## Run locally

```powershell
python -m pip install ".[api,test]"
python -m uvicorn carl.api:app --host 127.0.0.1 --port 8000
```

In a second PowerShell terminal, send the synthetic audit fixture:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/audit-fit -ContentType application/json -InFile evaluation/fit_audit_request.json
```

The demo yields supported graduation eligibility, contradicted experience, and unknown CGPA. Open `http://127.0.0.1:8000/docs` for the generated schemas.

| Endpoint | Host supplies | CARL returns |
|---|---|---|
| `POST /v1/preprocess` | Query and explicit applicable rules | Advisory normalization and evidence requirements |
| `POST /v1/validate` | Original response, structured claims or supported standalone prose, and scoped evidence | Findings, final answer, correction path, and provenance |
| `POST /v1/audit-fit` | Candidate and job IDs, active versions, requirement operators, and paired evidence IDs | Supported, contradicted, or unknown per structured reason |
| `POST /v1/policy/evaluate` | Host-confirmed policy and an exact request ID, action and target for the proposed call | `ALLOW`, `DENY`, or `NEEDS_CLARIFICATION` |

For policy enforcement, construct permissions from authenticated host context and confirmed user instructions. Use an action target that identifies the resource and operation parameters the host will actually dispatch. Evaluate immediately before execution. An explicit denial overrides any allow entry. If existing recommendations are unavailable, surface that limitation and evaluate any subsequent search as its own action. This endpoint accepts a policy for local evaluation. A caller-supplied policy cannot grant access to host tools on its own.

Example request to `/v1/policy/evaluate`. The response is `DENY`.

```json
{
  "policy": {"request_id": "demo", "denied_actions": ["new_job_search"]},
  "proposal": {"request_id": "demo", "action": "new_job_search", "target": "job-query"}
}
```

Place temporary user constraints in `request_context.temporary_constraints`. Attached hypothetical facts and model inferences stay in that request and do not supply verified evidence. Mark hypothetical or inferred records with `assertion_context` if they appear in a source graph. Leave persistent changes to a separately authorized host operation.

Use `lookup` for one scoped local recovery batch and `correct` for narrow numeric corrections followed by revalidation. Omit `correct` for a shadow pilot. Review unresolved findings before displaying returned text. Synchronous evidence providers must enforce their own I/O timeouts.

Use consistent units for ordered comparisons. For example, supply both candidate experience and job minimum in months. The audit checks evidence subject, field and version, and abstains when verified values disagree. The host is responsible for accurately mapping a requirement and its comparator from the source. If the host displays a narrative reason, render it from the audited structures or review its wording separately.

In a shadow pilot, omit the `correct` capability and record finding IDs, timing and outcomes under the host's privacy policy. Keep this demo bound to loopback. Before using candidate data in a deployment, the host needs authentication, request size and concurrency limits, service timeouts, and a retention policy. See the [adoption checklist](docs/ADOPTION_CHECKLIST.md).
