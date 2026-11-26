"""Integrated Copilot readiness — M2 baseline, simulated target, live deployment."""

from __future__ import annotations

import json
from typing import Any

from assessment.engine.report import build_report
from copilot.paths import CANONICAL_DATASET, M3_WAVES
from defender.readiness.evaluator import CopilotInformationSecurityReadiness, EXPECTED_BLOCKERS, M2_MATURITY
from intune.compliance.engine import CompliancePolicyEngine
from intune.inventory.catalogue import DeviceInventoryCatalogue
from purview.engine import InformationGovernanceEngine
from sharepoint.oversharing.engine import OversharingAssessmentEngine

READINESS_DIMENSIONS = [
    "tenant_readiness",
    "identity_conditional_access",
    "endpoint_compliance",
    "sharepoint_permissions_oversharing",
    "purview_classification_dlp",
    "security_posture",
    "knowledge_quality",
    "licensing",
    "agent_ownership",
    "human_approval_controls",
    "data_residency",
    "support_operational_monitoring",
]


def _status_from_gate(passed: bool | None, *, simulated_ok: bool | None = None) -> str:
    if passed is True:
        return "compliant"
    if passed is False:
        return "non_compliant"
    if simulated_ok is True:
        return "simulated_partial"
    if simulated_ok is False:
        return "non_compliant"
    return "unassessed"


class IntegratedCopilotReadinessEngine:
    def __init__(self) -> None:
        self._m2 = build_report()
        self._m8 = CopilotInformationSecurityReadiness().evaluate()
        self._purview = InformationGovernanceEngine()
        self._oversharing = OversharingAssessmentEngine()
        self._compliance = CompliancePolicyEngine()
        self._catalogue = DeviceInventoryCatalogue()
        self._dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        waves = json.loads(M3_WAVES.read_text(encoding="utf-8"))
        self._wave2 = next(w for w in waves["waves"] if w["id"] == "WAVE-2")

    def _knowledge_quality(self) -> dict[str, Any]:
        docs = self._dataset["digital_workplace"]["knowledge_documents"]
        authorised = sum(1 for d in docs if d.get("authorised_for_copilot_grounding"))
        total = len(docs)
        unmarked = sum(1 for d in docs if d.get("authorised_for_copilot_grounding") is None)
        return {
            "documents_total": total,
            "authorised_for_grounding": authorised,
            "unmarked_permission": unmarked,
            "state": "non_compliant" if unmarked > 0 else "simulated_partial",
        }

    def _licensing_summary(self) -> dict[str, Any]:
        assignments = self._dataset["identity"]["licence_assignments"]
        eligible = sum(1 for a in assignments if a.get("copilot_eligible"))
        assigned = sum(1 for a in assignments if a.get("copilot_assigned"))
        return {
            "copilot_eligible_seats": eligible,
            "copilot_assigned_seats": assigned,
            "state": "non_compliant" if assigned == 0 else "compliant",
        }

    def _endpoint_summary(self) -> dict[str, Any]:
        devices = self._catalogue.list_managed_devices()
        compliant = sum(1 for d in devices if d.compliance_state == "compliant")
        sample_non = sum(1 for d in devices if d.compliance_state != "compliant")
        return {
            "managed_devices": len(devices),
            "compliant_count": compliant,
            "non_compliant_count": sample_non,
            "state": "non_compliant" if sample_non > 0 else "compliant",
        }

    def assess(self) -> dict[str, Any]:
        m2_gate = self._m2["copilot_readiness"]["readiness_gate_passed"]
        blockers = self._m2["copilot_readiness"]["blockers"]["blocker_count"]
        maturity = self._m2["maturity"]["overall_maturity_score"]
        m8_sim = self._m8.get("simulated_target_control_validation", {})

        purview_findings = len(self._purview.scan_corpus()["findings"])
        overshare_count = self._oversharing.run_assessment()["finding_count"]

        knowledge = self._knowledge_quality()
        licensing = self._licensing_summary()
        endpoint = self._endpoint_summary()

        baseline_dimensions = {
            "tenant_readiness": _status_from_gate(False, simulated_ok=None),
            "identity_conditional_access": "non_compliant",
            "endpoint_compliance": endpoint["state"],
            "sharepoint_permissions_oversharing": "non_compliant",
            "purview_classification_dlp": "non_compliant",
            "security_posture": "non_compliant",
            "knowledge_quality": knowledge["state"],
            "licensing": "non_compliant",
            "agent_ownership": "non_compliant",
            "human_approval_controls": "simulated_partial",
            "data_residency": "unassessed",
            "support_operational_monitoring": "non_compliant",
        }

        simulated_dimensions = {
            "tenant_readiness": "simulated_partial",
            "identity_conditional_access": "non_compliant"
            if not m8_sim.get("identity_access_aligned")
            else "simulated_partial",
            "endpoint_compliance": "non_compliant"
            if not m8_sim.get("endpoint_compliance_met")
            else "simulated_partial",
            "sharepoint_permissions_oversharing": "non_compliant"
            if not m8_sim.get("oversharing_remediated")
            else "simulated_partial",
            "purview_classification_dlp": "non_compliant"
            if not m8_sim.get("dlp_findings_addressed")
            else "simulated_partial",
            "security_posture": "simulated_partial",
            "knowledge_quality": knowledge["state"],
            "licensing": licensing["state"],
            "agent_ownership": "non_compliant",
            "human_approval_controls": "simulated_partial",
            "data_residency": "unassessed",
            "support_operational_monitoring": "design-only",
        }

        live_dimensions = {
            dim: "non_compliant" if not m2_gate else baseline_dimensions.get(dim, "unassessed")
            for dim in READINESS_DIMENSIONS
        }
        if not m2_gate:
            live_dimensions["licensing"] = "non_compliant"
            live_dimensions["support_operational_monitoring"] = "non_compliant"

        return {
            "synthetic": True,
            "evidence_class": "assumed_synthetic",
            "disclaimer": "Unknown or missing evidence is not treated as compliance.",
            "m2_baseline_preserved": {
                "overall_maturity_score": maturity,
                "expected_maturity": M2_MATURITY,
                "copilot_gate_status": "failed" if not m2_gate else "passed",
                "blocker_count": blockers,
                "expected_blocker_count": EXPECTED_BLOCKERS,
                "readiness_gate_passed": m2_gate,
            },
            "deployment_gate_status": {
                "m2_copilot_gate_passed": m2_gate,
                "live_rollout_permitted": False,
                "wave_2_entry_requires": self._wave2["entry_criteria"],
            },
            "assessments": {
                "m2_baseline": {
                    "label": "Original M2 baseline",
                    "dimensions": baseline_dimensions,
                },
                "simulated_target_control": {
                    "label": "Simulated target-control readiness",
                    "dimensions": simulated_dimensions,
                    "m8_validation": m8_sim,
                },
                "live_deployment": {
                    "label": "Live deployment readiness",
                    "dimensions": live_dimensions,
                    "ready": False,
                },
            },
            "evidence_sources": {
                "purview_finding_count": purview_findings,
                "oversharing_finding_count": overshare_count,
                "knowledge_quality": knowledge,
                "licensing": licensing,
                "endpoint": endpoint,
            },
            "stale_or_missing_evidence_policy": "Dimensions marked unassessed must not satisfy gates.",
        }