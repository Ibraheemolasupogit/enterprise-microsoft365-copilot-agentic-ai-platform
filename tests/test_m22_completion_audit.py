"""M22 completion audit — artefacts, ADR-032 and gate honesty."""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

REQUIRED = [
    "enterprise_operations/__main__.py",
    "enterprise_operations/telemetry_contract.py",
    "enterprise_operations/readiness_gate.py",
    "enterprise_operations/data/telemetry_contract_v1.json",
    "enterprise_operations/data/runbooks.json",
    "docs/architecture/decisions/ADR-032-unified-enterprise-observability-operating-model.md",
    "docs/operations/observability-gap-assessment.md",
    "tests/test_m22_operations.py",
]


class M22ArtefactAudit(unittest.TestCase):
    def test_required_artefacts_exist(self) -> None:
        for rel in REQUIRED:
            self.assertTrue((REPO / rel).is_file(), rel)

    def test_adr_032_accepted(self) -> None:
        text = (REPO / "docs/architecture/decisions/ADR-032-unified-enterprise-observability-operating-model.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("Accepted (M22)", text)

    def test_output_honesty_flags(self) -> None:
        posture = REPO / "enterprise_operations/output/operational_operating_posture.json"
        if posture.is_file():
            payload = json.loads(posture.read_text(encoding="utf-8"))
            self.assertFalse(payload.get("production_deployment_authorized"))
            self.assertFalse(payload.get("native_monitoring_deployed"))


class M22ModuleExecution(unittest.TestCase):
    def test_module_exit_zero_when_outputs_present(self) -> None:
        out = REPO / "enterprise_operations/output/operational_readiness_assessment.json"
        if not out.is_file():
            proc = subprocess.run(
                ["python3", "-m", "enterprise_operations"],
                cwd=REPO,
                env={"PYTHONPATH": str(REPO), **dict(__import__("os").environ)},
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
        gate = json.loads(out.read_text(encoding="utf-8"))
        self.assertTrue(gate.get("local_operational_readiness_passed"))
        self.assertFalse(gate.get("copilot_rollout_readiness"))
        self.assertFalse(gate.get("native_production_operating_readiness"))


if __name__ == "__main__":
    unittest.main()