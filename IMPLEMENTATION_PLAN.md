# Minimal implementation plan

This plan is proposed for later approval; only Phase 0 is currently authorized.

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
