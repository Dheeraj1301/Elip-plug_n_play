# CARL — Career Agent Reliability Layer

CARL is a proposed, architecture-agnostic validation and adaptive fallback layer for AI-powered career assistants. This repository currently contains **Phase 0 only**: scope analysis, preliminary integration contracts, evidence formats, acceptance criteria, and a minimal implementation plan.

The Phase 1 checkpoint adds v1 Python contracts and evidence graph types. Run contract checks with `python -m pytest`. See [project memory](docs/PROJECT_MEMORY.md) for the repository index and retrieval plan.

## Phase 0 status

- The supplied master specification was reviewed.
- The referenced original technical proposal/PDF and captured product evidence were not supplied, so claims about actual Elip behavior remain unverified.
- Independently addressable and host-dependent problems are separated in [docs/PHASE_0_REPORT.md](docs/PHASE_0_REPORT.md).
- Preliminary contracts are in `contracts/`; the evaluation manifest template is in `evaluation/`.
- The proposal summary's question IDs and evidence needs are in [docs/REPLAY_SCOPE.md](docs/REPLAY_SCOPE.md).

## Review gate

Phase 1 must not begin until the owner approves this Phase 0 scope and supplies or explicitly waives the missing evidence listed in the report.

API expenditure to date: **USD 0.00**.
