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

Use consistent units for ordered comparisons. For example, supply both candidate experience and job minimum in months. The audit checks evidence subject, field and version, and abstains when verified values disagree. The host is responsible for accurately mapping a requirement and its comparator from the source. If the host displays a narrative reason, render it from the audited structures or review its wording separately.

In a shadow pilot, omit the `correct` capability and record finding IDs, timing and outcomes under the host's privacy policy. Keep this demo bound to loopback. Before using candidate data in a deployment, the host needs authentication, request size and concurrency limits, service timeouts, and a retention policy. See the [adoption checklist](docs/ADOPTION_CHECKLIST.md).
