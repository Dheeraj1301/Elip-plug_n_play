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

## Proposal-wide development simulation

Run `python -m evaluation.replay evaluation/proposal_simulation_v1.jsonl`. Each case scores exact findings, result status, and final response. All 28 development cases matched, including 18 cases with findings and 10 clean controls. One expected correction was verified. No model calls were made.

| Proposal area | Exact matches | Boundary exercised | Remaining limitation |
|---|---:|---|---|
| P01 Candidate consistency | 4/4 | Degree, scoped graduation correction, disputed evidence, project evidence recovery | Broader prose and resume ingestion |
| P02 Intent and output count | 4/4 | Extra results, unrelated recommendations in application history, clean history, missing displayed list | Host supplies intent and complete displayed item types. CARL reports issues without editing cards or changing internal routing. |
| P03 Conditional preferences | 4/4 | Allowed, denied and unverifiable exceptions, explicit exclusion | Host supplies confirmed rules and job evidence. |
| P04 Freshness and verification | 4/4 | Verified, outdated and contradicted status, unverified employer URL | Freshness classification comes from the host. No live employer lookup. |
| P05 Retrieval relevance | 4/4 | Structured production-agent match, contradiction, insufficient title, targeted evidence recovery | CARL checks returned claims. Search ranking and semantic interpretation of job descriptions remain outside this check. |
| P09 Personalization | 4/4 | Candidate and job evidence for stated claims, missing support on either side, unsupported proficiency | No direct scoring of explanation quality or inference of candidate-job fit from prose. |
| Combined | 4/4 | Clean combined output, four simultaneous findings, retrieval across subjects, contaminated application history and conflicting status | Each case tests host-visible evidence only. |

These new scenarios are development tests authored with knowledge of the implementation. The previous frozen 32-case suite remains separate. Neither suite measures actual Elip performance.

## Policy and isolation checkpoint

After the changes, both existing suites still matched 32/32 and 28/28. Ten added tests exercise scoped policy decisions and context isolation. Across six action families, the mock dispatched six authorized calls and zero calls for 24 denied or ambiguous proposals. A separate scenario dispatched neither unavailable history retrieval nor the explicitly forbidden search suggested by untrusted text. The tests also verified that temporary constraints and hypothetical or inferred facts did not change the next request or establish verified evidence.

In one local before-and-after run, adaptive in-process p50/p95 was 0.024/0.125 ms before and 0.026/0.206 ms after on the frozen suite. On the proposal suite it was 0.029/0.108 ms before and 0.026/0.144 ms after. These short runs are regression observations and do not establish an improvement or a service-level latency. Both suites made zero model calls and incurred $0.00 of API spend.
