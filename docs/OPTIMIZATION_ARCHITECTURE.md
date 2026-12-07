# Evidence-driven optimization review

Baseline commit `3cd6791` has advisory preprocessing, a post-response validator, bounded local evidence recovery, scoped numeric corrections, a paired-evidence fit audit and an optional HTTP adapter. The source tree and tracked tests were unchanged during the baseline run.

| Capability | Existing behavior | Minimum next change |
|---|---|---|
| Tool permission | Advisory preprocessing provides normalized queries and explicit rule planning. | Add a pure decision function at an optional host dispatch boundary. |
| Request isolation | Candidate validation filters on active resume version if supplied. Evidence conflicts cause abstention. | Keep ephemeral facts and constraints in a request-owned snapshot. Only explicitly authorized host writes can change persistent state. |
| Skill evidence | Versioned records carry source, status and value. | Add optional usage category and excerpt on evidence records. Keep absence and inference distinct from verified skill usage. |
| Response coverage | Scoped validation checks structured claims or narrowly supported prose. | Add check coverage to the result so a pass on a structured subset cannot imply verification of remaining prose. |
| Eligibility | Mandatory rules and fit audit already express satisfied, contradicted and unknown outcomes. | Share typed predicates where appropriate. Add confirmed-only result checks when per-job outcomes are available. Preserve conditional preferences as separate checks. |
| Recovery | One local keyed batch recovers missing evidence. Existing fallback returns uncertainty when recovery fails. | Add origin and separate vacancy, application and verification states. Consider an external provider only after adapter authorization and identity verification are designed. |

## First implementation checkpoint

Use a small typed policy action set for new search, existing recommendations, profile modification, preference modification, external browsing and application actions. Keep extraction advisory. Only host-confirmed constraints and request permissions participate in enforcement. Map host tool names to typed actions before dispatch. An explicit prohibition returns `DENY`. A missing or ambiguous authorization returns `NEEDS_CLARIFICATION`. Execute the mock or host action only after `ALLOW`. Bind the decision to the exact action and its scope. An unavailable list of existing recommendations returns an explicit limitation. Cover attempts to smuggle instructions through job descriptions or tool outputs.

Use the existing evidence graph for verified data. Add a request-owned context for hypothetical inputs, temporary constraints and inferences. Filter by origin and active version before validation and again when merging recovered records. Test consecutive requests for spillover and test conflicting or stale evidence from both initial and recovery providers. Host-controlled persistence remains outside the CARL library.

With pre-dispatch interception, the host can enforce tool decisions. With only input and output access, CARL operates as an advisory preprocessor and post-response validator. The host owns dispatch integration, permission mapping and authoritative state changes.

### Acceptance checks

- Zero executions for denied, unknown or ambiguous mock proposals. Positive controls execute exactly once.
- Zero new-search executions when existing recommendations are unavailable and the user forbids a new search.
- Zero persistent writes from temporary or hypothetical inputs. Current verified facts remain unchanged across consecutive requests.
- Existing compatibility tests and both replay suites continue to pass. Measure policy decisions, actual mock executions, response changes, and latency separately.

## Baseline and evidence limits

On one local run, 70 tests passed. The frozen synthetic suite matched 32/32 and the proposal development suite matched 28/28. Both reported 100% case-level precision and recall on their labeled inputs, zero false interventions, zero model calls and $0.00 estimated API spend. Adaptive p50/p95 latency was 0.024/0.125 ms and 0.029/0.108 ms respectively. These are in-process timings excluding fixture parsing and index construction. Mock unauthorized execution count and full-response coverage are not instrumented at this baseline.

Keep Q01–Q20 references in the existing replay inventory. For Q21–Q28, record the actual request, response, visible results, source IDs and timestamps, and any independently available execution trace. Q24's reported acknowledgment may inform a synthetic test. It does not independently establish which tool ran. Label fixtures based only on supplied summaries as synthetic or hypotheses. Keep independent captured evidence and reviewer fixtures separate.
