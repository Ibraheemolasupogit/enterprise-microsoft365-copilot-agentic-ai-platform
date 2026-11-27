"""M18 completion audit — extension governance, baselines, and evidence integrity."""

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


class M18AuditBaselineTests(unittest.TestCase):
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
        self.assertIn("R-27", ids)

    def test_m18_outputs_present(self) -> None:
        required = [
            "extensions/output/scenario_d_executive_operational_intelligence.json",
            "extensions/output/scenario_f_specialist_intelligence_extension.json",
            "extensions/output/custom_app_governed_access.json",
            "extensions/output/model_catalogue_manifest.json",
            "extensions/output/extensions_operating_posture.json",
            "docs/architecture/decisions/ADR-028-foundry-fabric-custom-application-extensions.md",
        ]
        for rel in required:
            self.assertTrue((REPO / rel).is_file(), rel)

    def test_operating_posture_honesty(self) -> None:
        posture = json.loads((REPO / "extensions/output/extensions_operating_posture.json").read_text(encoding="utf-8"))
        self.assertFalse(posture.get("live_foundry_executed"))
        self.assertFalse(posture.get("live_fabric_executed"))
        self.assertFalse(posture.get("native_m365_app_published"))
        self.assertTrue(posture.get("scenario_d_passed"))
        self.assertTrue(posture.get("scenario_f_passed"))
        self.assertTrue(posture.get("custom_app_passed"))

    def test_no_external_model_api_surface(self) -> None:
        text = (REPO / "extensions/foundry/providers/azure_reference.py").read_text(encoding="utf-8")
        self.assertIn("enabled = False", text)


if __name__ == "__main__":
    unittest.main()