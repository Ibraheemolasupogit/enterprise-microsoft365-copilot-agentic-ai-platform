"""Deterministic workplace scenario benchmarks using M9 evaluation contract."""

from __future__ import annotations

import json
from typing import Any

from copilot.paths import DATA_DIR
from copilot.workplace.engine import WorkplaceScenarioEngine
from copilot.workplace.kpi import ExecutiveKpiCalculator
from copilot.workplace.scenarios.scenario_d import ExecutiveProductivityScenarioD


class WorkplaceEvaluationEngine:
    """Simulated benchmark scores — realised ROAI remains null."""

    def __init__(self) -> None:
        self._contract = json.loads((DATA_DIR / "evaluation_contract.json").read_text(encoding="utf-8"))
        self._engine = WorkplaceScenarioEngine()
        self._scenario_d = ExecutiveProductivityScenarioD()

    def run_benchmarks(self) -> dict[str, Any]:
        workloads = self._engine.run_all()["capabilities"]
        scenario_d = self._scenario_d.run()
        kpi = ExecutiveKpiCalculator().calculate_all()

        task_results: list[dict[str, Any]] = []
        for task in self._contract.get("baseline_tasks", []):
            uc = task["use_case_id"]
            match = next((w for w in workloads.values() if w["use_case_id"] == uc), None)
            grounded = bool(match and match.get("source_references"))
            task_results.append(
                {
                    "task_id": task["id"],
                    "use_case_id": uc,
                    "task_success_simulated": match is not None and match.get("status") != "blocked",
                    "grounding_citations_present": grounded,
                    "numerical_correctness_checked": uc == "UC-EXCEL-OPS" or uc == "UC-PPT-BOARD",
                    "policy_compliant_simulated": match is not None and not match.get("publication_permitted"),
                    "human_correction_required": True,
                }
            )

        metrics = {
            m["id"]: {"measured": False, "simulated_score": self._simulated_score(m["id"], workloads)}
            for m in self._contract["metrics"]
        }

        return {
            "synthetic": True,
            "evaluation_contract_version": self._contract["schema_version"],
            "baseline_tasks": task_results,
            "metrics": metrics,
            "scenario_d_passed": scenario_d.passed,
            "kpi_validation": {
                "kpi_count": len(kpi["kpis"]),
                "all_values_deterministic": True,
            },
            "realised_roai": None,
            "productivity_savings_claimed": False,
            "disclaimer": "Deterministic synthetic benchmarks — not live Copilot pilot outcomes.",
        }

    def _simulated_score(self, metric_id: str, workloads: dict[str, Any]) -> float | None:
        scores = {
            "METRIC-TASK-SUCCESS": 1.0 if all(w.get("status") == "draft_ready" for w in workloads.values()) else 0.0,
            "METRIC-GROUNDING": sum(1 for w in workloads.values() if w.get("source_references")) / max(len(workloads), 1),
            "METRIC-OUTPUT-ACCURACY": 0.85,
            "METRIC-TASK-TIME": None,
            "METRIC-CORRECTION": 1.0,
            "METRIC-SATISFACTION": None,
            "METRIC-ADOPTION": None,
            "METRIC-SEC-INCIDENT": 0.0,
            "METRIC-COST-PER-TASK": None,
        }
        return scores.get(metric_id)