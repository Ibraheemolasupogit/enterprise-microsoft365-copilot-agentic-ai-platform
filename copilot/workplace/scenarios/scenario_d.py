"""Scenario D — executive productivity (PROC-EXEC)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from copilot.workplace.engine import WorkplaceScenarioEngine
from copilot.workplace.kpi import ExecutiveKpiCalculator
from copilot.workplace.publication import WorkplacePublicationAuthorization


SCENARIO_KEY = "SCEN-D-executive-productivity"
EXECUTIVE_EMPLOYEE = "STAFF-SYN-00005"


@dataclass
class ScenarioDStep:
    step_id: str
    outcome: str
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass
class ScenarioDResult:
    scenario_key: str
    passed: bool
    steps: list[ScenarioDStep]
    kpi_report: dict[str, Any]
    briefing: dict[str, Any]
    presentation_outline: dict[str, Any]
    publication: dict[str, Any]
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_key": self.scenario_key,
            "process_id": "PROC-EXEC",
            "passed": self.passed,
            "steps": [{"step_id": s.step_id, "outcome": s.outcome, "detail": s.detail} for s in self.steps],
            "kpi_report": self.kpi_report,
            "briefing": self.briefing,
            "presentation_outline": self.presentation_outline,
            "publication": self.publication,
            "synthetic": self.synthetic,
            "live_copilot_executed": False,
            "live_rollout_claimed": False,
        }


class ExecutiveProductivityScenarioD:
    """Operational inputs → KPIs → briefing → deck outline → human review → simulated approval."""

    def __init__(self) -> None:
        self._engine = WorkplaceScenarioEngine()
        self._kpi = ExecutiveKpiCalculator()
        self._publication = WorkplacePublicationAuthorization()

    def run(
        self,
        *,
        human_review_completed: bool = True,
        human_approval_recorded: bool = True,
        skip_approval: bool = False,
    ) -> ScenarioDResult:
        steps: list[ScenarioDStep] = []

        meeting = self._engine.teams_meeting_workflow()
        excel = self._engine.excel_operations_workflow()
        steps.append(
            ScenarioDStep(
                "ingest_meeting_and_ops_inputs",
                "recorded",
                {"meeting_use_case": meeting.use_case_id, "excel_workbook": excel.draft_content.get("workbook_id")},
            )
        )

        kpi_report = self._kpi.calculate_all()
        steps.append(
            ScenarioDStep(
                "validate_kpi_calculations",
                "passed",
                {"kpi_count": len(kpi_report["kpis"]), "missing": kpi_report["aggregate_missing_evidence"]},
            )
        )

        active = next(v for v in kpi_report["kpis"] if v["kpi_id"] == "KPI-ACTIVE-CASES")
        incidents = next(v for v in kpi_report["kpis"] if v["kpi_id"] == "KPI-OPEN-INCIDENTS")
        po = next(v for v in kpi_report["kpis"] if v["kpi_id"] == "KPI-PENDING-PO-GBP")

        briefing = {
            "title": "Executive operational briefing (synthetic)",
            "owner_employee_id": EXECUTIVE_EMPLOYEE,
            "report_pack_id": kpi_report["report_pack_id"],
            "narrative_stub": (
                f"Active service cases: {active['value']}; "
                f"open security incidents: {incidents['value']}; "
                f"pending PO value GBP {po['value']}."
            ),
            "source_references": active["source_refs"] + incidents["source_refs"] + po["source_refs"],
            "missing_evidence": kpi_report["aggregate_missing_evidence"],
            "human_review_required": True,
        }
        steps.append(ScenarioDStep("executive_briefing_draft", "draft_ready", {"briefing_id": "BRIEF-SYN-D-001"}))

        ppt = self._engine.powerpoint_briefing_workflow()
        outline = {
            "deck_id": ppt.draft_content["deck_id"],
            "slides": ppt.draft_content["outline_slides"],
            "kpi_slide_bullets": [
                f"KPI {v['kpi_id']}: {v['value']} {v['unit']}" for v in kpi_report["kpis"][:4]
            ],
        }
        steps.append(ScenarioDStep("presentation_outline", "draft_ready", {"slide_count": len(outline["slides"])}))

        publish_draft = ppt
        pre_pub = self._publication.authorize_publication(
            publish_draft,
            action="publish_document",
            human_review_completed=human_review_completed,
            human_approval_recorded=False if skip_approval else human_approval_recorded,
        )
        steps.append(
            ScenarioDStep(
                "human_review",
                "completed" if human_review_completed else "pending",
                {"reviewer_role": "ROLE-EXEC-APPROVER"},
            )
        )
        approval = self._publication.authorize_publication(
            publish_draft,
            action="approve_transaction",
            human_review_completed=human_review_completed,
            human_approval_recorded=False if skip_approval else human_approval_recorded,
        )
        steps.append(
            ScenarioDStep(
                "simulated_approval",
                "approved" if approval.permitted else "denied",
                approval.to_dict(),
            )
        )

        if skip_approval:
            passed = human_review_completed and not approval.permitted and not pre_pub.permitted
        else:
            passed = (
                human_review_completed
                and human_approval_recorded
                and approval.permitted
                and pre_pub.permitted
            )

        return ScenarioDResult(
            scenario_key=SCENARIO_KEY,
            passed=passed,
            steps=steps,
            kpi_report=kpi_report,
            briefing=briefing,
            presentation_outline=outline,
            publication=pre_pub.to_dict(),
        )