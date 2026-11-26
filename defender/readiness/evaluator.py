"""Copilot information-security readiness — does not pass live Copilot gate."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from assessment.engine.report import build_report
from defender.paths import CANONICAL_DATASET
from intune.compliance.engine import CompliancePolicyEngine
from intune.integration.entra import EntraIntuneIntegration
from purview.engine import InformationGovernanceEngine
from sharepoint.oversharing.engine import OversharingAssessmentEngine

EXPECTED_BLOCKERS = 26
M2_MATURITY = 1.15


class CopilotInformationSecurityReadiness:
    def __init__(self) -> None:
        self._purview = InformationGovernanceEngine()
        self._oversharing = OversharingAssessmentEngine()
        self._compliance = CompliancePolicyEngine()
        self._entra_intune = EntraIntuneIntegration()
        self._m2_report = build_report()

    def evaluate(self) -> dict[str, Any]:
        m2 = self._m2_report
        blockers = m2["copilot_readiness"]["blockers"]["blocker_count"]
        gate_passed = m2["copilot_readiness"]["readiness_gate_passed"]
        gate_status = "passed" if gate_passed else "failed"
        maturity = m2["maturity"]["overall_maturity_score"]

        corpus = self._purview.scan_corpus()
        overshare = self._oversharing.run_assessment()
        dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))

        retrieval_checks: list[dict[str, Any]] = []
        for doc in dataset["digital_workplace"]["knowledge_documents"][:5]:
            retrieval_checks.append(
                {
                    "document_id": doc["document_id"],
                    "authorised_for_copilot_grounding": doc.get("authorised_for_copilot_grounding"),
                    "permission_aware": doc.get("authorised_for_copilot_grounding") is not None,
                }
            )

        endpoint_sample = self._compliance.assess("DEV-SYN-00007")
        access = self._entra_intune.evaluate_access(
            identity_id="entra-STAFF-SYN-00007",
            employee_id="STAFF-SYN-00007",
            device_id="DEV-SYN-00007",
        )

        simulated_target_controls = {
            "permission_aware_retrieval_checks": all(c["permission_aware"] for c in retrieval_checks),
            "dlp_findings_addressed": len(corpus["findings"]) == 0,
            "oversharing_remediated": overshare["finding_count"] == 0,
            "endpoint_compliance_met": endpoint_sample.overall_state == "compliant",
            "identity_access_aligned": access.ca_decision == "allow",
        }

        return {
            "synthetic": True,
            "m2_baseline_preserved": {
                "overall_maturity_score": maturity,
                "expected_maturity": M2_MATURITY,
                "copilot_gate_status": gate_status,
                "blocker_count": blockers,
                "expected_blocker_count": EXPECTED_BLOCKERS,
            },
            "live_copilot_gate_passed": False,
            "simulated_target_control_validation": simulated_target_controls,
            "retrieval_checks": retrieval_checks,
            "purview_finding_count": len(corpus["findings"]),
            "oversharing_finding_count": overshare["finding_count"],
            "endpoint_compliance_state": endpoint_sample.overall_state,
            "identity_access_decision": access.ca_decision,
            "note": "Simulated target-control validation is separate from M2 Copilot gate",
        }