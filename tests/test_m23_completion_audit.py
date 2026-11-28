"""M23 completion audit — artefacts, ADR-033 and gate honesty."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

REQUIRED = [
    "business_transformation/__main__.py",
    "business_transformation/gate.py",
    "business_transformation/financial.py",
    "business_transformation/data/use_case_catalogue.json",
    "business_transformation/data/cost_assumptions.json",
    "docs/architecture/decisions/ADR-033-enterprise-adoption-business-value-rollout.md",
    "docs/adoption/executive-business-case.md",
    "tests/test_m23_business_transformation.py",
]


class M23ArtefactAudit(unittest.TestCase):
    def test_required_artefacts_exist(self) -> None:
        for rel in REQUIRED:
            self.assertTrue((REPO / rel).is_file(), rel)

    def test_adr_033_accepted(self) -> None:
        text = (
            REPO / "docs/architecture/decisions/ADR-033-enterprise-adoption-business-value-rollout.md"
        ).read_text(encoding="utf-8")
        self.assertIn("Accepted (M23)", text)

    def test_gate_honesty(self) -> None:
        gate_path = REPO / "business_transformation/output/business_transformation_gate.json"
        if gate_path.is_file():
            gate = json.loads(gate_path.read_text(encoding="utf-8"))
            self.assertFalse(gate["decisions"]["actual_pilot_authorization"])
            self.assertFalse(gate["decisions"]["enterprise_rollout_authorization"])
            self.assertFalse(gate.get("production_deployment_authorized"))


if __name__ == "__main__":
    unittest.main()