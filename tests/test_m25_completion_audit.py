"""M25 completion audit — artefacts, ADR-035 and gate honesty."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

REQUIRED = [
    "azure_deployment/__main__.py",
    "azure_deployment/gate.py",
    "azure_deployment/preflight.py",
    "azure_deployment/data/deployment_profile.json",
    "scripts/azure-preflight.sh",
    "docs/architecture/decisions/ADR-035-azure-container-deployment-scope.md",
    "docs/azure/deployment-readiness-assessment.md",
    "tests/test_m25_preflight.py",
]


class M25ArtefactAudit(unittest.TestCase):
    def test_required_artefacts_exist(self) -> None:
        for rel in REQUIRED:
            self.assertTrue((REPO / rel).is_file(), rel)

    def test_adr_035_accepted(self) -> None:
        text = (
            REPO / "docs/architecture/decisions/ADR-035-azure-container-deployment-scope.md"
        ).read_text(encoding="utf-8")
        self.assertIn("Accepted (M25)", text)

    def test_gate_honesty(self) -> None:
        gate_path = REPO / "azure_deployment/output/deployment_preflight_gate.json"
        self.assertTrue(gate_path.is_file(), "run python3 -m azure_deployment first")
        gate = json.loads(gate_path.read_text(encoding="utf-8"))
        self.assertFalse(gate["cloud_provisioning_authorised"])
        self.assertFalse(gate["native_production_deployment_authorised"])
        self.assertFalse(gate["cloud_provisioning_readiness"])
        self.assertGreater(len(gate["unresolved_deployment_blockers"]), 0)


if __name__ == "__main__":
    unittest.main()