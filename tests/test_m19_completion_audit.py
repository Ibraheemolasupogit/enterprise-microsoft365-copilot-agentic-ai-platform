"""M19 completion audit — baselines, artefacts and gate honesty."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"


class M19AuditBaselineTests(unittest.TestCase):
    def test_gates_checksum_risks(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)
        risks = (REPO / "docs/governance/risk-register.md").read_text(encoding="utf-8")
        active = risks.split("## Risk review cadence")[0]
        ids = re.findall(r"^\|\s*(R-\d+)\s*\|", active, re.MULTILINE)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("R-28", ids)

    def test_m19_outputs_present(self) -> None:
        required = [
            "security_assurance/output/security_evaluation_report.json",
            "security_assurance/output/local_security_readiness_assessment.json",
            "security_assurance/output/security_operating_posture.json",
            "security_assurance/output/evidence_integrity_manifest.json",
            "docs/security/enterprise-threat-model.md",
            "docs/architecture/decisions/ADR-029-unified-security-governance-human-approval.md",
        ]
        for rel in required:
            self.assertTrue((REPO / rel).is_file(), rel)

    def test_operating_posture_honesty(self) -> None:
        posture = json.loads(
            (REPO / "security_assurance/output/security_operating_posture.json").read_text(encoding="utf-8")
        )
        self.assertFalse(posture.get("production_deployment_authorized"))
        self.assertFalse(posture.get("native_platform_security_verified"))
        self.assertFalse(posture.get("nhs_accreditation_claimed"))
        self.assertFalse(posture.get("copilot_rollout_readiness_changed"))
        self.assertTrue(posture.get("m16_m17_reliability_debt_retained"))


if __name__ == "__main__":
    unittest.main()