# CARL: Career Agent Reliability Layer

CARL validates career-assistant responses against the candidate and job evidence supplied by the host application. It returns findings, source references, and a corrected response when a supported numeric correction can be revalidated. The Python library and local HTTP API use the same validation path.

Host orchestration teams can integrate CARL after response generation. If the host also exposes proposed tool calls, it can use CARL's policy decisions before dispatch.

## Problems addressed

| Problem | What CARL checks | What the host supplies |
|---|---|---|
| P01 Candidate consistency | Candidate claims against the active evidence version | Scoped facts and versions |
| P02 Intent and output consistency | Requested count and recommendations mixed into application history | Intent and the complete displayed list |
| P03 Conditional preferences | Explicit exclusions, qualifying exceptions and mandatory eligibility | Confirmed rules and job evidence |
| P04 Job verification | Supported, outdated, conflicting and missing listing claims | Verification status and sources |
| P05 Role relevance | Whether returned role claims have supporting evidence | Structured role claims and job facts |
| P09 Personalization | Whether a structured fit reason is supported by both candidate and job evidence | Paired evidence and the requirement operator |
| Q21/Q24/Q25 Request scope and tool permissions | Temporary constraints and permission checks for searches, updates, browsing and application actions | Confirmed request policy, scoped action and a pre-dispatch hook |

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
    H -->|Missing evidence and lookup unavailable| M[Return findings and unresolved issues]
    H -->|Issue already grounded| K{Safe correction available}
    J --> H2[Revalidate once]
    H2 -->|Pass| I
    H2 -->|Still flagged| K
    K -->|Yes| L{Correction passes revalidation}
    K -->|No| M
    L -->|Yes| N[Return corrected response]
    L -->|No| M
```

## Implementation history

| Phase | Delivered |
|---|---|
| 0–1 Scope and contracts | Problem mapping, evidence inventory, versioned Python and JSON contracts |
| 2 Validation | Candidate facts, preferences, eligibility, and response consistency |
| 3–4 Recovery and orchestration | Keyed local lookup, scoped correction, revalidation and pass-through |
| 5 Replay | Original, deterministic and adaptive variants on identical synthetic scenarios |
| Integration | Standalone CLI, local HTTP API, and paired candidate/job fit audit |
| Policy and context | Scoped tool decisions and request-local constraints. Hypothetical and inferred records cannot satisfy verified checks. |

The host enforces policy by evaluating a proposal immediately before dispatch and executing only the exact action authorized by `ALLOW`. See the [implementation plan](IMPLEMENTATION_PLAN.md) and [architecture notes](docs/OPTIMIZATION_ARCHITECTURE.md).

## Developer quickstart

Run from the repository root with Python 3.12 or newer.

```powershell
python -m pip install ".[api,test]"
python -m carl evaluation/demo_request.json
python -m pytest -q
python -m evaluation.replay evaluation/simulation_holdout_v1.jsonl --check-readiness
python -m evaluation.replay evaluation/proposal_simulation_v1.jsonl
```

The CLI demo returns `CORRECTED`, changes the synthetic value from `7.8` to `8.47`, and makes zero model calls.

## Local API

```powershell
python -m uvicorn carl.api:app --host 127.0.0.1 --port 8000
```

Example request from a second terminal.

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/validate -ContentType application/json -InFile evaluation/demo_request.json
```

The [integration guide](INTEGRATION.md) covers request contracts, policy enforcement, and a shadow rollout. The local API runs directly on Python.

## Evaluation and evidence appendix

The [evaluation report](EVALUATION.md) explains the synthetic suites and their limits. The [evidence appendix index](docs/EVIDENCE_APPENDIX.md) and linked manifest map Q01–Q28 to the privately held appendix and identify screenshot-backed and text-only records.
