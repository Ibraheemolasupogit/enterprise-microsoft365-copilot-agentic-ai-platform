"""M23 business transformation evidence generation."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from business_transformation.baseline import build_baseline_catalogue
from business_transformation.blockers import build_blocker_traceability
from business_transformation.dashboard import build_business_value_payload
from business_transformation.financial import build_financial_bundle
from business_transformation.gate import evaluate_business_transformation_gate
from business_transformation.licensing import build_persona_licensing_matrix
from business_transformation.markdown import render_executive_business_case, render_solution_narrative
from business_transformation.paths import DATA_DIR, DOCS_DIR, OUTPUT_DIR
from business_transformation.prioritisation import UseCasePrioritisationEngine
from business_transformation.rollout import build_rollout_plan


def _write(name: str, payload: dict[str, Any]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def _write_text(rel: Path, content: str) -> None:
    rel.parent.mkdir(parents=True, exist_ok=True)
    rel.write_text(content, encoding="utf-8")
    print(f"Wrote {rel}")


def _load(name: str) -> dict[str, Any]:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def main() -> int:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    baseline = build_baseline_catalogue()
    _write("business_baseline_catalogue.json", baseline)

    value_drivers = _load("value_drivers.json")
    _write("value_drivers.json", value_drivers)

    use_cat = _load("use_case_catalogue.json")
    _write("use_case_catalogue.json", use_cat)

    engine = UseCasePrioritisationEngine()
    prioritisation = engine.prioritise()
    _write("use_case_prioritisation_report.json", prioritisation)

    buy_build = _load("buy_build_decisions.json")
    _write("buy_build_assessment.json", buy_build)

    licensing_strategy = _load("licensing_strategy.json")
    _write("licensing_strategy.json", licensing_strategy)

    persona = build_persona_licensing_matrix()
    _write("persona_licensing_matrix.json", persona)

    costs = _load("cost_assumptions.json")
    _write("cost_assumption_catalogue.json", costs)

    financial = build_financial_bundle()
    _write("financial_model.json", financial)
    _write("annual_cash_flow_schedule.json", {"schedule": financial.get("cash_flow_schedule"), "schedule_gbp": financial.get("cash_flow_schedule_gbp")})
    _write("tco_model.json", financial["tco"])
    _write("benefit_model.json", financial["benefits"])
    _write("roi_roai_model.json", {"roi": financial["roi"], "roai": financial["roai"], "npv": financial["npv"]})
    _write("investment_scenario_analysis.json", financial["scenarios"])
    _write("sensitivity_analysis.json", {"one_way": engine.sensitivity_weights("business_value", [-0.05, 0.0, 0.05])})

    maturity = _load("maturity_roadmap.json")
    _write("ai_maturity_roadmap.json", maturity)

    blockers = build_blocker_traceability()
    _write("blocker_traceability.json", blockers)

    rollout = build_rollout_plan()
    _write("phased_rollout_plan.json", rollout)

    pilots = _load("pilot_protocols.json")
    _write("pilot_evaluation_methodology.json", pilots)

    adoption = _load("adoption_metrics_catalogue.json")
    _write("adoption_measurement_catalogue.json", adoption)

    kpis = _load("benefit_kpi_register.json")
    _write("benefit_realisation_register.json", kpis)

    stakeholders = _load("stakeholder_matrix.json")
    _write("stakeholder_engagement_matrix.json", stakeholders)

    change = _load("change_management_programme.json")
    _write("change_management_programme.json", change)

    training = _load("training_matrix.json")
    _write("training_enablement_matrix.json", training)

    risks = _load("residual_business_risks.json")
    _write("residual_business_risks.json", risks)

    gate = evaluate_business_transformation_gate()
    _write("business_transformation_gate.json", gate)

    dashboard = build_business_value_payload()
    _write("business_value_dashboard.json", dashboard)

    exec_case = _load("executive_business_case.json")
    _write_text(
        DOCS_DIR / "executive-business-case.md",
        render_executive_business_case(exec_case, financial, gate),
    )
    narrative = _load("solution_engineering_narrative.json")
    _write_text(DOCS_DIR / "solution-engineering-narrative.md", render_solution_narrative(narrative))
    _write_text(DOCS_DIR / "buy-versus-build-assessment.md", json.dumps(buy_build, indent=2) + "\n")
    _write_text(DOCS_DIR / "licensing-strategy.md", json.dumps(licensing_strategy, indent=2) + "\n")
    _write_text(DOCS_DIR / "phased-rollout-plan.md", json.dumps(rollout, indent=2) + "\n")

    if not gate.get("local_m23_business_design_gate_passed"):
        print("M23 business design gate FAILED:", gate.get("failures"), file=sys.stderr)
        return 1
    print("M23 business transformation design gate passed; pilot/rollout remain blocked")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())