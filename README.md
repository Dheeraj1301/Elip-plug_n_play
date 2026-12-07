# CARL — Career Agent Reliability Layer

CARL is an architecture-agnostic validation and adaptive fallback layer for AI-powered career assistants. The Phase 2 checkpoint supports deterministic validation through `carl.validators.validate`.

The Phase 1 checkpoint adds v1 Python contracts and evidence graph types. Run contract checks with `python -m pytest`. See [project memory](docs/PROJECT_MEMORY.md) for the repository index and retrieval plan.

## Phase 0 status

- The supplied master specification was reviewed.
- The referenced original technical proposal/PDF and captured product evidence were not supplied, so claims about actual Elip behavior remain unverified.
- Independently addressable and host-dependent problems are separated in [docs/PHASE_0_REPORT.md](docs/PHASE_0_REPORT.md).
- Preliminary contracts are in `contracts/`; the evaluation manifest template is in `evaluation/`.
- The proposal summary's question IDs and evidence needs are in [docs/REPLAY_SCOPE.md](docs/REPLAY_SCOPE.md).

## Review gate

Phase 2 accepts host-supplied structured claims and verified evidence. Set `job_id` for job rules. Rules currently use scalar equality with conjunctive criteria. Conditional exceptions use `when` and `requires` maps. Conflicting verified records remain unresolved. The validator reports findings and keeps the original response available. Response correction, targeted recovery, prose extraction and real-data replay remain pending.

API expenditure to date: **USD 0.00**.
