# CARL project memory

| Node | Links |
|---|---|
| Scope and phase gates | [Phase 0 report](PHASE_0_REPORT.md) → [implementation plan](../IMPLEMENTATION_PLAN.md) |
| Replay cases | [Question mapping](REPLAY_SCOPE.md) → [case template](../evaluation/CASE_TEMPLATE.md) → [evidence manifest](../evaluation/evidence_manifest.csv) |
| Candidate and job evidence | [Versioned contracts](../carl/contracts.py) → M01 facts, M02 preferences and eligibility, M03 response consistency |
| Missing evidence | M01–M03 → M04 keyed recovery → M05 bounded fallback |
| Release | Offline replay → approved live-model experiments if needed → integration demo → Docker handoff |

Phase 1 adds versioned evidence nodes and typed links. [Phase 3 recovery](../carl/recovery.py) indexes records by subject, field and version. It returns exact requested buckets and may include direct links between selected records. It reports lookup count and serialized result size. An evidence bucket that exceeds the record limit stays deferred to avoid hiding conflicts. The [Phase 4 orchestrator](../carl/orchestrator.py) uses these lookups after validation identifies missing fields. Model token savings remain unmeasured.

Codex and Claude Code can start with this file and inspect the linked files relevant to a commit. Update this index when ownership, phase status, or file locations change.
