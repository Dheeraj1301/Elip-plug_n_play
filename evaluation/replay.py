"""Run identical offline cases through baseline, validation and fallback."""

import argparse
import json
from collections import Counter
from math import ceil
from pathlib import Path
from typing import Literal

from pydantic import Field

from carl.adapters import extract_standalone_candidate_claim
from carl.contracts import Contract, EvidenceGraph, PostRequest
from carl.orchestrator import run
from carl.recovery import LocalEvidenceProvider
from carl.validators import validate


class ReplayCase(Contract):
    case_id: str
    evidence_class: Literal["captured_product", "synthetic", "injected_error"]
    source_ref: str = Field(min_length=1)
    split: Literal["development", "held_out"]
    request: PostRequest
    job_id: str | None = None
    recoverable: EvidenceGraph = Field(default_factory=EvidenceGraph)
    expected_findings: set[str] = Field(default_factory=set)
    accepted_final_responses: list[str] = Field(default_factory=list)
    expected_adaptive_status: Literal[
        "PASS", "CORRECTED", "PARTIALLY_VERIFIED", "NEEDS_EVIDENCE",
        "NEEDS_CLARIFICATION", "FAILED",
    ] | None = None


def replay(cases: list[ReplayCase]) -> dict:
    if not cases or len({case.case_id for case in cases}) != len(cases):
        raise ValueError("replay requires at least one case and unique case IDs")
    if len({(case.split, case.evidence_class) for case in cases}) != 1:
        raise ValueError("run each evidence class and split separately")
    rows = []
    for case in cases:
        provider = LocalEvidenceProvider(case.recoverable)
        # run() extracts standalone claims before validating; give the deterministic
        # variant the same claims so the comparison isolates the fallback stages.
        extracted = extract_standalone_candidate_claim(case.request)
        deterministic_input = case.request.model_copy(update={"claims": [extracted]}) if extracted else case.request
        variants = {
            "baseline": None,
            "deterministic": validate(deterministic_input, job_id=case.job_id),
            "adaptive": run(case.request, job_id=case.job_id, provider=provider),
        }
        verified_sources = {
            record.id: record.source_ref
            for record in case.request.evidence.records + case.recoverable.records
        }
        for variant, result in variants.items():
            original = case.request.original_response
            final = result.final_response if result else original
            findings = (result.issues + result.unresolved) if result else []
            observed = {finding.check_id for finding in findings}
            expected = case.expected_findings
            changed = final != original
            citations = {evidence_id for finding in findings for evidence_id in finding.evidence_ids}
            invalid_citations = {
                evidence_id for evidence_id in citations
                if evidence_id not in verified_sources
                or result.evidence_provenance.get(evidence_id) != verified_sources[evidence_id]
            }
            rows.append({
                "case_id": case.case_id, "source_ref": case.source_ref, "variant": variant,
                "status": result.status if result else None, "expected": sorted(expected),
                "observed": sorted(observed), "changed": changed,
                "correctable": bool(case.accepted_final_responses) and original not in case.accepted_final_responses,
                "accepted_change": changed and final in case.accepted_final_responses,
                "unaccepted_change": changed and bool(case.accepted_final_responses) and final not in case.accepted_final_responses,
                "unscored_change": changed and not case.accepted_final_responses,
                "citation_count": len(citations), "invalid_citations": sorted(invalid_citations),
                "path": result.fallback_path if result else [],
                "latency_ms": result.execution_duration_ms if result else 0,
                "llm_calls": result.llm_calls if result else 0,
                "token_usage": result.token_usage.model_dump() if result and result.token_usage else None,
                "api_cost_usd": result.estimated_api_cost_usd if result else 0,
            })
    metrics = {}
    for variant in ("baseline", "deterministic", "adaptive"):
        selected = [row for row in rows if row["variant"] == variant]
        matrix = Counter()
        for row in selected:
            expected, observed = set(row["expected"]), set(row["observed"])
            # A positive case is detected only when every expected finding is
            # observed; flagging an unrelated check must not count as a hit.
            if expected:
                matrix["tp" if expected <= observed else "fn"] += 1
            else:
                matrix["fp" if observed else "tn"] += 1
        times = sorted(row["latency_ms"] for row in selected)
        tokens = [row["token_usage"] for row in selected if row["token_usage"] is not None]
        correctable = sum(row["correctable"] for row in selected)
        citations = sum(row["citation_count"] for row in selected)
        false_interventions = sum(row["changed"] and not row["expected"] for row in selected)
        accepted = sum(row["accepted_change"] and row["correctable"] for row in selected)
        def ratio(numerator, denominator):
            return numerator / denominator if denominator else None
        metrics[variant] = {
            **{key: matrix[key] for key in ("tp", "fp", "tn", "fn")},
            "precision": ratio(matrix["tp"], matrix["tp"] + matrix["fp"]),
            "recall": ratio(matrix["tp"], matrix["tp"] + matrix["fn"]),
            "missed_findings": sum(len(set(row["expected"]) - set(row["observed"])) for row in selected),
            "unexpected_findings": sum(len(set(row["observed"]) - set(row["expected"])) for row in selected),
            "correction_success_rate": ratio(accepted, correctable),
            "false_intervention_rate": ratio(false_interventions, matrix["tn"] + matrix["fp"]),
            "unaccepted_changes": sum(row["unaccepted_change"] for row in selected),
            "unscored_changes": sum(row["unscored_change"] for row in selected),
            "evidence_reference_validity": ratio(citations - sum(len(row["invalid_citations"]) for row in selected), citations),
            "fallback_activation_rate": sum("targeted_recovery" in row["path"] or
                                            "deterministic_correction" in row["path"] for row in selected) / len(selected),
            "p50_latency_ms": times[ceil(len(times) * 0.50) - 1],
            "p95_latency_ms": times[ceil(len(times) * 0.95) - 1],
            "llm_calls": sum(row["llm_calls"] for row in selected),
            "reported_tokens": {key: sum(item[key] for item in tokens)
                                for key in ("input_tokens", "output_tokens")} if tokens else None,
            "estimated_api_cost_usd": sum(row["api_cost_usd"] for row in selected)
            if all(row["api_cost_usd"] is not None for row in selected) else None,
        }
    adaptive_rows = {row["case_id"]: row for row in rows if row["variant"] == "adaptive"}
    mismatches, critical, unscored = [], [], []
    for case in cases:
        row = adaptive_rows[case.case_id]
        reasons = []
        if not case.expected_adaptive_status or not case.accepted_final_responses:
            unscored.append(case.case_id)
        else:
            if row["status"] != case.expected_adaptive_status:
                reasons.append("status")
            if row["observed"] != row["expected"]:
                reasons.append("findings")
            if row["unaccepted_change"] or (row["correctable"] and not row["accepted_change"]):
                reasons.append("response")
        if row["llm_calls"] or (row["changed"] and not row["expected"]) or (
            row["status"] == "PASS" and any(key.startswith("eligibility.") for key in row["expected"])
        ):
            critical.append(case.case_id)
        if reasons:
            mismatches.append({"case_id": case.case_id, "dimensions": reasons})
    scored = len(cases) - len(unscored)
    passed = scored - len(mismatches)
    readiness = {
        "scored": scored, "passed": passed,
        "exact_case_pass_rate": passed / scored if scored else None,
        "mismatches": mismatches, "unscored": unscored, "critical": critical,
    }
    return {"evidence_class": cases[0].evidence_class, "split": cases[0].split,
            "case_count": len(cases), "metrics": metrics, "readiness": readiness, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path, help="JSONL replay cases")
    parser.add_argument("--check-readiness", action="store_true",
                        help="require a fully scored synthetic holdout at or above 97%%")
    args = parser.parse_args()
    cases = [ReplayCase.model_validate_json(line)
             for line in args.cases.read_text(encoding="utf-8").splitlines() if line.strip()]
    report = replay(cases)
    print(json.dumps(report, indent=2))
    if args.check_readiness:
        readiness = report["readiness"]
        if (report["split"] != "held_out" or report["evidence_class"] != "synthetic"
                or readiness["unscored"] or readiness["critical"]
                or (readiness["exact_case_pass_rate"] or 0) < 0.97):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
