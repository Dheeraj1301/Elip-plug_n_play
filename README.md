# CARL — Career Agent Reliability Layer

CARL is a Python library and local API for checking an existing career assistant's responses against verified evidence. It can preserve a correct response, flag an unsupported answer, recover missing local evidence, or make and recheck a narrowly scoped correction. A host that exposes proposed actions before dispatch can also use CARL's optional policy gate.

## Problems addressed

| Problem | What CARL checks | What the host supplies |
|---|---|---|
| P01 Candidate consistency | Candidate claims against the active evidence version | Scoped facts and versions |
| P02 Intent and output consistency | Requested count and recommendations mixed into application history | Intent and the complete displayed list |
| P03 Conditional preferences | Explicit exclusions, qualifying exceptions and mandatory eligibility | Confirmed rules and job evidence |
| P04 Job verification | Supported, outdated, conflicting and missing listing claims | Verification status and sources |
| P05 Role relevance | Whether returned role claims have supporting evidence | Structured role claims and job facts |
| P09 Personalization | Whether a structured fit reason is supported by both candidate and job evidence | Paired evidence and the requirement operator |
| Q21/Q24/Q25 optimization | Request-local context and optional gating of new searches, updates, browsing and application actions | Confirmed request policy, scoped action and a pre-dispatch hook for enforcement |

## Request flow

```mermaid
flowchart TD
    A[Host request and scoped context] --> B[Optional advisory preprocessing]
    B --> C{Host proposes a tool action}
    C -->|Interception available| D{CARL policy decision}
    D -->|ALLOW| E[Host dispatches the scoped action]
    D -->|DENY or NEEDS_CLARIFICATION| F[Host stops that action or asks for clarification]
    C -->|Response only| G[Host supplies original response]
    E --> G
    G --> H[Deterministic evidence and response checks]
    H -->|Applicable checks pass| I[Return original response]
    H -->|Missing evidence and lookup allowed| J[One targeted local recovery batch]
    H -->|Issue already grounded| K{Safe correction available}
    J --> H2[Revalidate once]
    H2 -->|Pass| I
    H2 -->|Still flagged| K
    K -->|Yes| L[Apply and revalidate scoped correction]
    K -->|No| M[Return findings and unresolved issues]
```

## Implementation by phase

| Phase | Delivered |
|---|---|
| 0–1 Scope and contracts | Problem mapping, evidence inventory, versioned Python and JSON contracts |
| 2 Validation | Candidate facts, preferences, eligibility, and response consistency |
| 3–4 Recovery and orchestration | Keyed local lookup, scoped correction, revalidation and pass-through |
| 5 Replay | Original, deterministic and adaptive variants on identical synthetic scenarios |
| Integration | Standalone CLI, local HTTP API, and paired candidate/job fit audit |
| Optimization checkpoint | Typed policy decisions and request-local constraints, with hypothetical and inferred evidence excluded from verified checks |

The [implementation plan](IMPLEMENTATION_PLAN.md) and [optimization architecture](docs/OPTIMIZATION_ARCHITECTURE.md) track the next review gates. The policy gate returns decisions. Enforcement requires the host to evaluate a proposal immediately before dispatch and execute the exact authorized action only after `ALLOW`.

## Run the prototype

From the repository root, use Python 3.12 or newer:

```powershell
python -m pip install ".[api,test]"
python -m carl evaluation/demo_request.json
python -m pytest -q
python -m evaluation.replay evaluation/simulation_holdout_v1.jsonl --check-readiness
python -m evaluation.replay evaluation/proposal_simulation_v1.jsonl
```

The CLI demo returns `CORRECTED`, changes the synthetic value from `7.8` to `8.47`, and makes zero model calls.

## Use the local API

```powershell
python -m uvicorn carl.api:app --host 127.0.0.1 --port 8000
```

In a second terminal, call the validation endpoint:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/validate -ContentType application/json -InFile evaluation/demo_request.json
```

See the [integration guide](INTEGRATION.md) for endpoint contracts, policy decisions, fit audit examples, and a shadow-pilot checklist. Run the prototype with Python alone. Docker and client-specific packaging are optional.

## Evaluation and evidence appendix

The [evaluation report](EVALUATION.md) explains the synthetic suites and their limits. The [evidence appendix index](docs/EVIDENCE_APPENDIX.md) and linked manifest map Q01–Q28 to the privately held appendix and identify screenshot-backed and text-only records.
