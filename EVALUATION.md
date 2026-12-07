# Offline replay

## Pre-submission simulation target

The standalone demo will simulate a host career assistant using CARL's public request and response contracts. Before submission, use a versioned, labeled synthetic dataset with separate development and held-out cases. Access to Elip's private code, website integration, and production performance measurements belongs to the post-submission review.

Use 98% as the target for exact case pass rate on the frozen held-out simulation, with 97% as the minimum for review. A case passes only if its expected findings, status, and response behavior all match. Report the numerator, denominator, and counts by scenario. Include correct controls, factual contradictions, conditional preferences, conflicting and missing evidence, budget limits, and cases where a correction could invalidate a downstream claim. Treat unauthorized calls, unsupported eligibility passes, and changes to correct responses as separate failures that require resolution before packaging. Review every remaining mismatch and record its severity. The current four-case smoke test does not measure this target.

Assess live integration feasibility and actual Elip performance separately when an authorized host boundary becomes available.

Set `expected_adaptive_status` and `accepted_final_responses` on each readiness case. Run `python -m evaluation.replay evaluation/simulation_holdout_v1.jsonl --check-readiness`. The command exits nonzero for a development run, an unscored case, a critical failure, or an exact-case rate below 97%.

The first frozen synthetic suite contains 32 cases with expectations committed before the run in `0566002`. The adaptive variant matched 32 of 32, including 10 correct controls and six expected automatic corrections. The gate recorded zero critical failures and zero model calls. The suite was authored with knowledge of the implementation and includes related case families, so the result measures conformance to these scenarios. It does not estimate performance on independently designed cases or on Elip. Add reviewer-authored scenarios in a separate suite to test broader coverage.

From the repository root, run `python -m evaluation.replay evaluation/synthetic_smoke.jsonl` and `python -m pytest -q -rx`. The replay emits one JSON report with aggregate metrics and case-level outcomes. Keep private reports and artifacts outside Git.

Use one evidence class and dataset split per run. Each JSONL line names its source artifact, initial response, request evidence, recoverable evidence, expected finding identifiers, and accepted final answers if available. Include correct controls. Freeze held-out cases and their labels before opening them for evaluation.

Detection is scored per case: a case with expected findings is a true positive only when every expected finding is observed, so flagging an unrelated check counts as a false negative. Separate missed and unexpected finding counts expose mismatches within a case. A positive finding can be a factual issue or an unresolved verification need. Citation validity checks that the cited ID and provenance match the supplied evidence. It does not establish that a source is authoritative. Exact accepted answers score corrections. Unscored changes require manual review for newly introduced errors. Undefined rates are emitted as JSON null.

## Synthetic development run

Four fixtures cover a correct numeric answer, two erroneous standalone numeric answers, and one erroneous prose answer. Results are from one local run with an in-memory evidence index. Latency reflects the validation or fallback call and excludes fixture parsing and index construction.

| Variant | TP | FP | TN | FN | Corrections | p50 added ms | p95 added ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original baseline | 0 | 0 | 1 | 3 | 0 of 3 | 0 | 0 |
| Deterministic | 3 | 0 | 1 | 0 | 0 of 3 | 0.011 | 0.023 |
| Adaptive | 3 | 0 | 1 | 0 | 2 of 3 | 0.027 | 0.223 |

The correct control stayed unchanged and the prose case retained its unresolved finding. The run made zero model calls and cost $0.00. These fixtures are development checks with no basis for statistical inference about real cases. A captured replay and token comparison remain pending.

The regression suite also checks that a verified Gurugram exception can satisfy its corresponding soft location preference and that Bengaluru/Bangalore aliases compare equally in city fields. The synthetic smoke run covers candidate facts separately.
