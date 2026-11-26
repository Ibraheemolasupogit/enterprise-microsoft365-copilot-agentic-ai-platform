"""M9 Copilot readiness, pilot selection, prioritisation and ROAI tests."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from assessment.engine.report import build_report
from copilot.authorization import CopilotRolloutAuthorization, M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from copilot.evaluation.roai import RoaiEstimationEngine
from copilot.paths import CANONICAL_DATASET, OUTPUT_DIR
from copilot.pilot.selection import PilotSelectionEngine
from copilot.readiness.integrated import IntegratedCopilotReadinessEngine
from copilot.usecases.prioritisation import UseCasePrioritisationEngine
from intune.contracts import ComplianceAssessmentResult
from intune.integration.entra import IntegratedAccessDecision
from intune.inventory.catalogue import STALE_EVIDENCE_DAYS

MANIFEST = Path(__file__).resolve().parents[1] / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"


class M2BaselinePreservationTests(unittest.TestCase):
    def test_m2_maturity_and_blockers_unchanged(self):
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        self.assertFalse(report["copilot_readiness"]["readiness_gate_passed"])

    def test_m4_checksum_unchanged(self):
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)
        self.assertEqual(manifest.get("synthetic"), True)


class IntegratedReadinessTests(unittest.TestCase):
    def test_three_assessment_modes_present(self):
        assessment = IntegratedCopilotReadinessEngine().assess()
        self.assertIn("m2_baseline", assessment["assessments"])
        self.assertIn("simulated_target_control", assessment["assessments"])
        self.assertIn("live_deployment", assessment["assessments"])

    def test_live_deployment_not_ready(self):
        assessment = IntegratedCopilotReadinessEngine().assess()
        live = assessment["assessments"]["live_deployment"]
        self.assertFalse(live["ready"])
        self.assertFalse(assessment["deployment_gate_status"]["live_rollout_permitted"])

    def test_unassessed_not_compliant(self):
        assessment = IntegratedCopilotReadinessEngine().assess()
        residency = assessment["assessments"]["m2_baseline"]["dimensions"]["data_residency"]
        self.assertEqual(residency, "unassessed")


class PilotSelectionTests(unittest.TestCase):
    def test_no_authorised_participants_while_gate_failed(self):
        cohort = PilotSelectionEngine().select()
        self.assertEqual(cohort["authorised_participants"], [])
        self.assertFalse(cohort["deployment_gate_passed"])

    def test_deterministic_selection(self):
        a = PilotSelectionEngine().select()
        b = PilotSelectionEngine().select()
        ids_a = [p["employee_id"] for p in a["proposed_candidates"]]
        ids_b = [p["employee_id"] for p in b["proposed_candidates"]]
        self.assertEqual(ids_a, ids_b)
        self.assertEqual(len(ids_a), 7)

    def test_ineligible_participants_while_gates_failed(self):
        cohort = PilotSelectionEngine().select()
        for participant in cohort["proposed_candidates"]:
            self.assertFalse(participant["authorised"])
            self.assertIn("DEPLOYMENT_GATE_FAILED", participant["reasons"])

    @patch("copilot.pilot.selection.EntraIntuneIntegration")
    @patch("copilot.pilot.selection.CompliancePolicyEngine")
    @patch("copilot.pilot.selection.OversharingAssessmentEngine")
    def test_hypothetical_eligible_cohort_after_prerequisites(
        self,
        mock_overshare_cls,
        mock_compliance_cls,
        mock_entra_cls,
    ):
        mock_overshare_cls.return_value.run_assessment.return_value = {"finding_count": 0}
        mock_compliance_cls.return_value.assess.return_value = ComplianceAssessmentResult(
            device_id="DEV-SYN-TEST",
            overall_state="compliant",
            reason_codes=[],
            findings=[],
            fail_closed=False,
        )
        mock_entra_cls.return_value.evaluate_access.return_value = IntegratedAccessDecision(
            ca_decision="allow",
            device_compliance_used="compliant",
            reason_codes=[],
            fail_closed=False,
        )
        cohort = PilotSelectionEngine().select(deployment_gates_resolved=True)
        self.assertTrue(cohort["hypothetical"])
        eligible = cohort["eligible_candidates"]
        self.assertGreater(len(eligible), 0)
        self.assertEqual(cohort["authorised_participants"], [])


class PrioritisationTests(unittest.TestCase):
    def test_invalid_weights_rejected(self):
        engine = UseCasePrioritisationEngine()
        with self.assertRaises(ValueError):
            engine.prioritise({"criteria_weights": {"business_value": 0.5, "feasibility": 0.1}})

    def test_estimated_not_measured(self):
        result = UseCasePrioritisationEngine().prioritise()
        for uc in result["prioritised_use_cases"]:
            self.assertEqual(uc["benefit_type"], "estimated")
            self.assertIsNone(uc["measured_outcome"])


class RoaiTests(unittest.TestCase):
    def test_realised_roai_null(self):
        result = RoaiEstimationEngine().estimate({"pilot_seats": 5, "months": 3})
        self.assertIsNone(result["realised_roai"])
        self.assertFalse(result["productivity_savings_claimed"])

    def test_invalid_assumptions(self):
        errors = RoaiEstimationEngine().validate_assumptions({"pilot_seats": -1})
        self.assertIn("pilot_seats must be positive", errors)

    def test_benefit_requires_rate_when_hours_provided(self):
        errors = RoaiEstimationEngine().validate_assumptions(
            {"estimated_hours_saved_per_user_month": 2.0}
        )
        self.assertTrue(any("blended_hourly_rate" in e for e in errors))


class RolloutAuthorizationTests(unittest.TestCase):
    def test_premature_rollout_denied(self):
        report = build_report()
        auth = CopilotRolloutAuthorization().authorise(
            m2_gate_passed=report["copilot_readiness"]["readiness_gate_passed"],
            blocker_count=report["copilot_readiness"]["blockers"]["blocker_count"],
            maturity_score=report["maturity"]["overall_maturity_score"],
        )
        self.assertFalse(auth.live_rollout_permitted)
        self.assertIn("M2_COPILOT_GATE_FAILED", auth.reason_codes)

    def test_stale_evidence_constant_exposed(self):
        self.assertGreater(STALE_EVIDENCE_DAYS, 0)


class OutputArtifactTests(unittest.TestCase):
    def test_generated_outputs_exist(self):
        expected = [
            "copilot_readiness_assessment.json",
            "pilot_cohort_proposal.json",
            "use_case_prioritisation.json",
            "roai_illustration.json",
        ]
        for name in expected:
            path = OUTPUT_DIR / name
            self.assertTrue(path.is_file(), f"missing {name}")
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(doc.get("synthetic") or doc.get("disclaimer"))


if __name__ == "__main__":
    unittest.main()