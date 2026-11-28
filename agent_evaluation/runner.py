"""M20 unified evaluation runner."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from agent_evaluation.case_evaluator import CaseEvaluator
from agent_evaluation.contracts import EvaluationCaseContract
from agent_evaluation.fault_injection import FAULT_MATRIX
from agent_evaluation.gate import evaluate_gate
from agent_evaluation.paths import DATA_DIR, OUTPUT_DIR
from agent_evaluation.performance import collect_local_performance_report
from agent_evaluation.reliability_harness import run_reliability_probes
from agent_evaluation.verification_debt import build_closure_report
from agent_evaluation.portfolio_summary import build_portfolio_summary
from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
def _load_cases() -> list[EvaluationCaseContract]:
    raw = json.loads((DATA_DIR / "golden_evaluation_dataset.json").read_text(encoding="utf-8"))
    return [EvaluationCaseContract.from_dict(c) for c in raw["cases"]]


def run_evaluation() -> dict[str, Any]:
    evaluator = CaseEvaluator()
    case_results = [evaluator.evaluate(c) for c in _load_cases()]
    reliability = run_reliability_probes()
    from agent_evaluation.policy_paths import resolve_threshold_policy_path

    gate = evaluate_gate(
        case_results=case_results,
        reliability_probe_results=reliability,
        policy_path=resolve_threshold_policy_path(),
    )
    performance = collect_local_performance_report()
    debt = build_closure_report(run_tests=False)

    m2 = build_report()
    manifest_path = DATA_DIR.parent.parent / "enterprise" / "output" / "manifest.json"
    checksum = json.loads(manifest_path.read_text(encoding="utf-8"))["checksum_sha256"]

    return {
        "milestone": "M20",
        "synthetic": True,
        "deterministic_local_evaluation": True,
        "generative_model_evaluation": False,
        "native_microsoft_evaluation_executed": False,
        "m2_maturity_score": m2["maturity"]["overall_maturity_score"],
        "m2_copilot_blockers": m2["copilot_readiness"]["blockers"]["blocker_count"],
        "m2_gate_unchanged": (
            m2["maturity"]["overall_maturity_score"] == M2_EXPECTED_MATURITY
            and m2["copilot_readiness"]["blockers"]["blocker_count"] == M2_EXPECTED_BLOCKERS
        ),
        "m4_checksum_sha256": checksum,
        "case_results": [asdict(c) for c in case_results],
        "reliability_probes": reliability,
        "evaluation_gate": gate,
        "verification_debt_closure": debt,
        "fault_injection_matrix": [f.to_dict() for f in FAULT_MATRIX],
        "local_performance": performance,
        "dataset_manifest": json.loads((DATA_DIR / "golden_evaluation_dataset.json").read_text(encoding="utf-8")),
        "scenario_coverage": json.loads((DATA_DIR / "scenario_coverage_matrix.json").read_text(encoding="utf-8")),
        "threshold_policy": json.loads((DATA_DIR / "evaluation_threshold_policy.json").read_text(encoding="utf-8")),
    }


def write_outputs(payload: dict[str, Any]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    mapping = {
        "aggregate_evaluation_results.json": {
            "gate": payload["evaluation_gate"],
            "m2_gate_unchanged": payload["m2_gate_unchanged"],
            "metrics_summary": payload["evaluation_gate"]["metrics_summary"],
        },
        "evaluation_case_results.json": payload["case_results"],
        "evaluation_readiness_gate.json": payload["evaluation_gate"],
        "reliability_fault_matrix.json": {"probes": payload["reliability_probes"], "fault_sequences": payload["fault_injection_matrix"]},
        "verification_debt_closure_register.json": payload["verification_debt_closure"],
        "local_performance_report.json": payload["local_performance"],
        "evaluation_operating_posture.json": {
            "milestone": "M20",
            "evaluation_gate_passed": payload["evaluation_gate"]["evaluation_gate_passed"],
            "m16_m17_reliability_debt_substantially_addressed": payload["reliability_probes"].get("all_passed"),
            "m16_m17_reliability_debt_fully_closed": payload["verification_debt_closure"]["all_debt_closed"],
            "deterministic_local_evaluation_only": True,
        },
        "residual_limitations.json": {
            "items": [
                "No live LLM-as-judge or Microsoft-hosted evaluation executed.",
                "M17 A2A retry exhaustion on bounded mutations partially retained.",
                "Concurrent runtime isolation covers configured NOVA_* worker paths only.",
                "Local laptop timings are not production capacity evidence.",
            ]
        },
    }
    for name, body in mapping.items():
        (OUTPUT_DIR / name).write_text(json.dumps(body, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    summary_md = build_portfolio_summary(payload)
    (OUTPUT_DIR / "evaluation_portfolio_summary.md").write_text(summary_md, encoding="utf-8")