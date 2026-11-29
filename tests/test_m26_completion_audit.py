"""M26 completion audit — artefacts, ADR-036 and gate honesty."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from azure_deployment.m26_gate import M26_REQUIRED, evaluate_m26_assurance_gate

REPO = Path(__file__).resolve().parents[1]


class M26ArtefactAudit(unittest.TestCase):
    def test_required_artefacts_exist(self) -> None:
        for rel in M26_REQUIRED:
            self.assertTrue((REPO / rel).is_file(), rel)

    def test_adr_036_accepted(self) -> None:
        text = (
            REPO / "docs/architecture/decisions/ADR-036-cloud-authentication-and-container-runtime.md"
        ).read_text(encoding="utf-8")
        self.assertIn("Accepted (M26)", text)

    def test_gate_denies_cloud_authorisation(self) -> None:
        gate = evaluate_m26_assurance_gate(skip_docker_build=True)
        self.assertFalse(gate["acceptance_criteria"]["actual_cloud_deployment_completed"])
        self.assertFalse(gate["acceptance_criteria"]["human_provisioning_authorisation"])
        self.assertFalse(gate["acceptance_criteria"]["live_entra_integration_verified"])


if __name__ == "__main__":
    unittest.main()