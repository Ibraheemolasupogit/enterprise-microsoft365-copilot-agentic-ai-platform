"""M8 Microsoft Defender, Purview and oversharing tests."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from assessment.engine.report import build_report
from defender.authorization import DefenderAuthorizationService
from defender.correlation.engine import IncidentCorrelationEngine
from defender.readiness.evaluator import CopilotInformationSecurityReadiness, EXPECTED_BLOCKERS, M2_MATURITY
from defender.scenarios.scenario_e import SecurityIncidentScenarioE, SCENARIO_E_INCIDENT
from enterprise.generator.engine import checksum_sha256, generate_dataset
from intune.authorization import IntuneAuthorizationService
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE
from purview.engine import InformationGovernanceEngine
from purview.paths import CANONICAL_DATASET
from sharepoint.oversharing.engine import OversharingAssessmentEngine

MANIFEST = Path(__file__).resolve().parents[1] / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"


class CorrelationTests(unittest.TestCase):
    def test_correlates_scenario_e_incident(self):
        engine = IncidentCorrelationEngine()
        incidents = engine.correlate()
        match = [i for i in incidents if i.incident_id == SCENARIO_E_INCIDENT]
        self.assertEqual(len(match), 1)
        self.assertGreaterEqual(len(match[0].alert_ids), 3)
        self.assertIn(match[0].severity.value, ("high", "critical"))

    def test_product_responsibility_distinction(self):
        roles = IncidentCorrelationEngine().product_responsibilities()
        self.assertIn("defender_for_endpoint", roles)
        self.assertIn("defender_xdr", roles)


class AuthorizationTests(unittest.TestCase):
    def test_unauthorized_containment_denied(self):
        svc = DefenderAuthorizationService()
        result = svc.authorize(
            role_id="ROLE-SEC-READER",
            action="security.incident.contain",
            incident_id=SCENARIO_E_INCIDENT,
            human_approval=False,
        )
        self.assertEqual(result.decision, "deny")

    def test_containment_requires_approval_and_revalidation(self):
        svc = DefenderAuthorizationService()
        missing = svc.authorize(
            role_id="ROLE-SEC-ANALYST",
            action="security.incident.contain",
            incident_id=SCENARIO_E_INCIDENT,
            human_approval=False,
        )
        self.assertEqual(missing.decision, "deny")
        not_revalidated = svc.authorize(
            role_id="ROLE-SEC-ANALYST",
            action="security.incident.contain",
            incident_id=SCENARIO_E_INCIDENT,
            human_approval=True,
            approval_revalidated=False,
        )
        self.assertEqual(not_revalidated.decision, "deny")

    def test_missing_approval_denied(self):
        svc = DefenderAuthorizationService()
        result = svc.authorize(
            role_id="ROLE-SEC-ANALYST",
            action="security.incident.contain",
            incident_id=SCENARIO_E_INCIDENT,
        )
        self.assertIn("CONTAINMENT_REQUIRES_HUMAN_APPROVAL", result.reason_codes)


class ScenarioETests(unittest.TestCase):
    def test_scenario_e_happy_path(self):
        result = SecurityIncidentScenarioE().run()
        self.assertTrue(result.passed)

    def test_scenario_e_fails_without_revalidation(self):
        result = SecurityIncidentScenarioE().run(approval_revalidated=False)
        self.assertFalse(result.passed)


class PurviewTests(unittest.TestCase):
    def test_dlp_blocks_sensitive_external_share(self):
        engine = InformationGovernanceEngine()
        outcome = engine.evaluate_dlp("DOC-SYN-0010", external_share=True)
        self.assertIn("DLP-NOVA-EXFIL-001", outcome["dlp_violations"])

    def test_retention_conflict(self):
        engine = InformationGovernanceEngine()
        outcome = engine.evaluate_retention("DOC-SYN-0015")
        self.assertIn("RETENTION_HOLD_CONFLICT", outcome["conflicts"])

    def test_sharing_separate_from_label(self):
        engine = InformationGovernanceEngine()
        outcome = engine.evaluate_sharing("DOC-SYN-0007")
        self.assertTrue(outcome["access_authorization_separate_from_label"])
        self.assertIn("BROAD_PERMISSION", outcome["sharing_violations"])

    def test_sensitive_disclosure_finding_in_corpus(self):
        findings = InformationGovernanceEngine().scan_corpus()["findings"]
        planes = {f["control_plane"] for f in findings}
        self.assertTrue({"dlp", "sharing"}.intersection(planes))


class OversharingTests(unittest.TestCase):
    def test_excessive_permissions_finding(self):
        report = OversharingAssessmentEngine().run_assessment()
        categories = {f["category"] for f in report["findings"]}
        self.assertIn("excessive_permissions", categories)
        self.assertTrue(all(not r["authorized_execution"] for r in report["remediation_register"]))

    def test_prioritised_findings_deterministic(self):
        first = OversharingAssessmentEngine().run_assessment()
        second = OversharingAssessmentEngine().run_assessment()
        self.assertEqual(first["findings"], second["findings"])


class CopilotReadinessTests(unittest.TestCase):
    def test_m2_baseline_unchanged(self):
        report = CopilotInformationSecurityReadiness().evaluate()
        baseline = report["m2_baseline_preserved"]
        self.assertEqual(baseline["overall_maturity_score"], M2_MATURITY)
        self.assertEqual(baseline["blocker_count"], EXPECTED_BLOCKERS)
        self.assertEqual(baseline["copilot_gate_status"], "failed")
        self.assertFalse(report["live_copilot_gate_passed"])

    def test_simulated_target_validation_separate(self):
        report = CopilotInformationSecurityReadiness().evaluate()
        self.assertIn("simulated_target_control_validation", report)
        m2 = build_report()
        self.assertEqual(m2["maturity"]["overall_maturity_score"], 1.15)


class CrossExposureTests(unittest.TestCase):
    def test_cross_user_grounding_denied_when_not_authorised(self):
        dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        doc = next(d for d in dataset["digital_workplace"]["knowledge_documents"] if d["document_id"] == "DOC-SYN-0010")
        self.assertFalse(doc["authorised_for_copilot_grounding"])

    def test_permission_aware_retrieval_flag_present(self):
        report = CopilotInformationSecurityReadiness().evaluate()
        self.assertTrue(all(c["permission_aware"] for c in report["retrieval_checks"]))


class RegressionTests(unittest.TestCase):
    def test_m4_checksum_unchanged(self):
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)

    def test_m4_regeneration_checksum(self):
        dataset = generate_dataset(seed=42)
        body = {k: v for k, v in dataset.items() if k != "metadata"}
        self.assertEqual(checksum_sha256(body), EXPECTED_CHECKSUM)

    def test_m7_read_vs_write_regression(self):
        svc = IntuneAuthorizationService()
        read = svc.authorize_read_compliance(role_id="ROLE-ENDPOINT-READER", device_id=SCENARIO_B_DEVICE)
        self.assertEqual(read.decision, "allow")
        write = svc.authorize_remediation(
            role_id="ROLE-ENDPOINT-READER",
            action="device.remediate.compliance",
            device_id=SCENARIO_B_DEVICE,
            approved_troubleshooting=True,
        )
        self.assertEqual(write.decision, "deny")


if __name__ == "__main__":
    unittest.main()