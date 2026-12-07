# Phase 0 report

## Executive finding

CARL is feasible as an independently testable post-processing library for claims backed by evidence provided at its boundary. A preprocessing adapter is also feasible, but it cannot control a host agent's internal retrieval, tools, streaming, or actions without explicit host integration. The strongest initial proof of concept is M01–M03 plus a bounded M05; M04 should begin as keyed evidence lookup, not semantic retrieval.

The supplied material is a master specification, not the referenced original technical proposal or an evidence dataset. Consequently, this report defines testable hypotheses and interfaces but makes no finding about actual Elip behavior or integration feasibility.

## Problem-to-module mapping

| Problem | Module | Independent detection/correction | Host access needed | Phase 0 decision |
|---|---|---|---|---|
| P01 candidate fact inconsistency | M01, M03 | Yes, when verified versioned facts and response claims are supplied | Needed only to obtain evidence automatically | Core |
| P02 incorrect intent handling | M03 | Partly; detect irrelevant returned content against an explicit request type | Needed to prevent internal searches/tools | Narrow scope |
| P03 conditional preferences | M02 | Yes, when rules are explicit and user-confirmed | Needed to enforce upstream recommendation generation | Core |
| P04 freshness/source verification | M03, M04 | Partly; validate timestamps, provenance, and conflicts supplied or retrievable | Live authoritative source access may be needed | Limited |
| P05 semantic retrieval precision | M04 | Only as an offline recovery experiment | Host access needed to improve internal retrieval | Defer semantic retrieval |
| P07 resume change mapping | M01, M03 | Yes, with resume versions and fact provenance | Needed to observe host update behavior | Later extension |
| P08 feedback persistence | M06 | A local scoped store is independent | Host integration required to affect future recommendations | Defer |
| P09 personalization depth | M02, M03, M04 | Validate explicit job-responsibility links to candidate evidence and identify unsupported fit claims | Implicit personalization needs host context | Core output validation |
| P12 hyperlink navigation | M07 | Technically independent with consent and controls | Not required, but external network authorization is | Optional/defer |
| P06 mobile UI | None | No | Product UI access | Exclude |
| P10 streaming consistency | None initially | No | Streaming protocol/event access | Exclude |
| P11 action sequencing | None initially | No | Tool/action orchestration and records | Exclude |

## Preliminary integration contracts

### Pre-processing boundary

Input: request ID, user query, optional candidate identifier, versioned facts, preferences, job evidence, allowed capabilities, budget, and consent. Output: normalized context, applicable check identifiers, required evidence keys, and unresolved ambiguities.

This output is advisory unless the host explicitly consumes it. CARL cannot claim to suppress host retrieval or actions.

### Post-processing boundary

Input: the original request and response, optional structured claims, relevant evidence, metadata, and records. Output: original/final response, per-check status, issues with evidence, actions, unresolved items, fallback path, timing, calls/tokens/cost, and provenance.

Post-processing alone is the minimum viable integration. `PASS` is scoped to checks actually run.

### Behavioral guarantees to test

- Missing evidence yields `NEEDS_EVIDENCE`, `NEEDS_CLARIFICATION`, or a scoped partial result—not an invented fact.
- Deterministic correction changes only supported claim spans and triggers dependent-check revalidation.
- Conflicting authoritative sources remain explicit unless a documented priority rule resolves them.
- Execution terminates after configured bounded stages.

The draft machine-readable shapes are in `contracts/request.schema.json` and `contracts/result.schema.json`. They are preliminary and intentionally permissive until Phase 1.

## Evidence collection format

Each replay case must have a manifest row plus separately stored, anonymized artifacts. Required labels are: `captured_product`, `verified_ground_truth`, `synthetic`, `injected_error`, and `hypothesis`. Each record must identify provenance, capture/verification time, version, consent class, split, and checks that it supports.

Development and held-out evaluation cases must be separated before validator tuning. A captured response may be paired with injected errors, but the derived case must be labeled `injected_error`, not captured behavior.

See `evaluation/evidence_manifest.csv` and `evaluation/CASE_TEMPLATE.md`.

## Missing evidence

1. The referenced original technical proposal/PDF.
2. The 20 captured questions and complete responses, including timestamps and displayed metadata.
3. Screenshots or exports establishing the reported contradictions.
4. Approximately five consented, anonymized resumes and their version histories.
5. Independently verified candidate fact records and verification method.
6. Full job descriptions, structured job metadata, source URLs, and capture times.
7. Explicit preference rules, especially the user-confirmed definition of “exceptional.”
8. Application records for any application-history claims.
9. Correct-response cases needed to measure false intervention.
10. Host integration facts: available boundary, structured claims, timeouts, streaming, and correction-display behavior.

## Measurable acceptance criteria

### Phase 0 gate

- Every proposed problem is classified as independent, partial, host-dependent, deferred, or excluded.
- Every core module has defined inputs, outputs, evidence dependencies, and limits.
- Evidence format prevents synthetic/captured conflation and defines a held-out split.
- Phase 1 plan contains no paid calls and no optional extension work.

### Proposed core proof-of-concept gates (to approve later)

- All schema examples validate; unknown/missing evidence has explicit outcomes.
- On a frozen held-out set, report confusion matrices and 95% bootstrap confidence intervals rather than imposing an unsupported accuracy target before dataset inspection.
- False intervention rate is reported separately and every changed correct response is reviewed.
- Deterministic fact corrections achieve exact evidence agreement and introduce zero known contradictions in dependent revalidation tests.
- Every issue cites an evidence identifier and provenance record.
- Level 0 uses zero LLM calls; retry/correction/review bounds are enforced in tests.
- Benchmarks report p50/p95 added latency, invocation count, tokens when available, and cost; no claim is made about Elip's internal savings.

Numeric go/no-go thresholds for precision, recall, and latency should be set after evidence inventory and before opening the held-out set.

## Challenged assumptions and simplifications

- “Plug-and-play” must mean portable contracts, not universal integration. Evidence availability and host boundaries are prerequisites.
- Claim extraction from unrestricted prose may require a model; the first dataset should prefer structured claims or narrow deterministic patterns.
- A generic rule-engine dependency is unnecessary initially; typed predicates and three-valued logic are enough.
- M04 initially needs an evidence-provider interface and keyed lookup, not a vector database.
- M05 should be a small explicit transition function, not a workflow or multi-agent framework.
- FastAPI, Anthropic, SQLite, PyMuPDF, HTTPX, and Playwright are all optional until a validated use case requires each one.
- Automated rewriting can create new errors. Prefer issue annotation or templated span correction for the first proof of concept.
- Five resumes may be adequate for feasibility but not broad generalization; evaluation conclusions must reflect dataset size and composition.

## Minimal implementation plan

1. **Phase 1 — contracts and corpus:** freeze v1 Pydantic models; define source priority; ingest anonymized evidence; create development/held-out split; validate manifests.
2. **Phase 2 — deterministic core:** implement M01, M02, and narrowly scoped M03; unit-test pass-through, contradictions, unknowns, and conflicts.
3. **Phase 3 — targeted recovery:** add an evidence-provider protocol and keyed in-memory/file adapter; measure whether unresolved cases justify semantic retrieval.
4. **Phase 4 — bounded fallback:** implement explicit states, deterministic correction, a mock reasoning provider, revalidation, and termination tests.
5. **Phase 5 — offline evaluation:** freeze code, replay identical inputs for baseline/deterministic/fallback variants, and publish raw results plus metrics.

Later phases and optional modules require separate approval. Phase 6 additionally requires verified current provider pricing and explicit permission for each live experiment budget.

## Phase conclusion

Phase 0 documentation is complete subject to review, but the evidence-review portion is blocked by missing source artifacts. No implementation acceptance claim is made. API expenditure: **USD 0.00**.
