# CARL — Career Agent Reliability Layer

CARL is an architecture-agnostic validation and adaptive fallback layer for AI-powered career assistants. Use `carl.orchestrator.run` for the offline fallback path and `carl.validators.validate` for validation alone.

Run the standalone simulator from the repository root with `python -m carl evaluation/demo_request.json`. It accepts a JSON envelope containing the simulated host request and optional recoverable evidence. A path of `-` reads standard input. Results are JSON on standard output, and malformed input exits with code 2.

The Phase 1 checkpoint adds v1 Python contracts and evidence graph types. Run contract checks with `python -m pytest`. See [project memory](docs/PROJECT_MEMORY.md) for the repository index and retrieval plan.

## Phase 0 status

- The supplied master specification was reviewed.
- The referenced original technical proposal/PDF and captured product evidence were not supplied, so claims about actual Elip behavior remain unverified.
- Independently addressable and host-dependent problems are separated in [docs/PHASE_0_REPORT.md](docs/PHASE_0_REPORT.md).
- Preliminary contracts are in `contracts/`; the evaluation manifest template is in `evaluation/`.
- The proposal summary's question IDs and evidence needs are in [docs/REPLAY_SCOPE.md](docs/REPLAY_SCOPE.md).
- The offline replay command, metrics, and measured synthetic results are in [EVALUATION.md](EVALUATION.md).

## Review gate

Supply structured claims and verified evidence. Set `job_id` for job rules. Rules use scalar equality with conjunctive criteria, and conditional exceptions use `when` and `requires` maps. Conflicting verified records remain unresolved.

Enable the `lookup` capability and pass a local evidence provider to permit one recovery batch. Enable `correct` to permit correction of a standalone numeric answer or a supported single-claim CGPA or graduation sentence. CARL revalidates every proposed correction. Hosts should inspect unresolved findings before displaying the returned response. The time budget is checked between stages. Synchronous custom providers must enforce their own I/O timeouts. Bare `cgpa` values are compared to explicit `/10` notation on the same scale. Hosts with a different grading scale should supply scale-specific evidence and avoid ambiguous bare values.

Use `carl.adapters.preprocess` for advisory request normalization and rule planning. When the host supplies no claims, the orchestrator can check standalone CGPA and graduation-year sentences. Broader prose extraction, model-assisted correction and real-data replay remain pending.

See the [adoption checklist](docs/ADOPTION_CHECKLIST.md) for submission evidence and a shadow pilot plan.

See the [local HTTP integration guide](INTEGRATION.md) for response validation and paired candidate/job evidence audits.

API expenditure to date: **USD 0.00**.
