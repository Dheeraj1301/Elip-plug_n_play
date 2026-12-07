"""Local JSON entry point for simulating a host career assistant."""

import argparse
import sys
from pathlib import Path

from pydantic import Field, ValidationError

from .contracts import Contract, EvidenceGraph, PostRequest, PostResult
from .orchestrator import run
from .recovery import LocalEvidenceProvider


class SimulationRequest(Contract):
    request: PostRequest
    job_id: str | None = None
    recoverable: EvidenceGraph = Field(default_factory=EvidenceGraph)


def simulate(envelope: SimulationRequest) -> PostResult:
    return run(envelope.request, job_id=envelope.job_id,
               provider=LocalEvidenceProvider(envelope.recoverable))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="UTF-8 JSON file or '-' for standard input")
    args = parser.parse_args()
    try:
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        envelope = SimulationRequest.model_validate_json(raw)
    except (OSError, UnicodeError, ValidationError):
        print("Could not read a valid CARL simulation request.", file=sys.stderr)
        return 2
    print(simulate(envelope).model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
