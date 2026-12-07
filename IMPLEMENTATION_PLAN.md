# Minimal implementation plan

The original phases below describe the path to the existing offline baseline and API. The optimization review establishes the next approval gate.

## Evidence-driven optimization

1. **Policy and isolation.** Add a typed pre-execution decision function and request-local context. Test every action family using fake dispatchers and independent execution counters. Check that hypothetical facts, temporary constraints and unauthorized writes cannot affect a subsequent request. Review before the next optimization.
2. **Evidence and coverage.** Add usage classification and explicit validation coverage. Reuse versioned facts and existing eligibility comparisons. Add confirmed-only recommendation findings when the host provides per-job eligibility. Review before expanding retrieval.
3. **Provenance and recovery.** Add structured origin and separate vacancy, application and verification states. Measure the benefit of local targeted recovery first. External retrieval and single-model correction require separate review and authorization.

The [architecture review](docs/OPTIMIZATION_ARCHITECTURE.md) records the baseline, proposed boundaries and acceptance checks. Q21–Q28 currently refer to the supplied brief's summaries. Capture-backed replay requires the original artifacts. Preserve the existing Q01–Q20 mapping and synthetic suites.

## Phase 1 — Contracts and ground truth

Freeze versioned Pydantic request/result/evidence models, document source priority and conflicts, ingest anonymized evidence, and lock development versus held-out splits.

Exit gate: schemas and manifest validation pass; required evidence is available or explicitly waived; no paid calls.

## Phase 2 — Deterministic validators

Implement candidate facts, three-valued preference/eligibility rules, and narrowly scoped response/metadata consistency checks. Prefer structured claims; keep natural-language extraction behind an adapter.

Exit gate: pass-through, contradiction, unknown, conflict, and safe correction tests pass; correct cases remain unchanged.

## Phase 3 — Targeted evidence recovery

Implement an evidence-provider protocol and keyed local adapter. Measure unresolved cases before considering semantic retrieval.

Exit gate: only requested evidence keys are accessed; provenance and unavailable-evidence behavior are tested.

## Phase 4 — Bounded fallback

Implement an explicit state transition function, deterministic corrections, mock provider, revalidation, and safe termination. Limit to one correction and one optional review.

Exit gate: all paths terminate; Level 0 makes zero model calls; budget and retry limits are enforced.

## Phase 5 — Offline evaluation

Replay identical frozen inputs for baseline, deterministic, and adaptive variants. Publish raw outcomes, confusion matrices, correction and intervention metrics, p50/p95 overhead, and zero/observed API cost.

Exit gate: results are reproducible and distinguish captured behavior from synthetic or injected cases.

Phases 6–8 and M06/M07 require separate approval. Phase 6 also requires verified pricing and explicit authorization for paid calls.

After the integration demo, evaluate Docker packaging and separate Codex and Claude Code plugin adapters around the same CARL library. The user plans to finish Docker verification on their Docker-enabled system.
