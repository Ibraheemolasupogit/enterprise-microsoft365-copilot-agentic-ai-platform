"""M20 completion audit — artefacts, ADR-030 and gate honesty."""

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


class M20CompletionAuditTests(unittest.TestCase):
    def test_required_artefacts(self) -> None:
        required = [
            "agent_evaluation/runner.py",
            "agent_evaluation/gate.py",
            "agent_evaluation/data/golden_evaluation_dataset.json",
            "agent_evaluation/data/verification_debt_register.json",
            "docs/governance/verification-debt-register.md",
            "docs/architecture/decisions/ADR-030-enterprise-agent-evaluation-reliability.md",
            "docs/agent-evaluation/microsoft-platform-evaluation-reference.md",
            "docs/agent-evaluation/regression-execution-strategy.md",
            "integration/reliability/durable_operations.py",
            "integration/reliability/mutation_reconciliation.py",
        ]
        for rel in required:
            self.assertTrue((REPO / rel).is_file(), rel)

    def test_risk_register_unique_ids(self) -> None:
        risks = (REPO / "docs/governance/risk-register.md").read_text(encoding="utf-8")
        active = risks.split("## Risk review cadence")[0]
        ids = re.findall(r"^\|\s*(R-\d+)\s*\|", active, re.MULTILINE)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("R-29", ids)

    def test_evaluation_posture_honesty(self) -> None:
        out = REPO / "agent_evaluation/output/evaluation_operating_posture.json"
        if out.exists():
            posture = json.loads(out.read_text(encoding="utf-8"))
            self.assertTrue(posture.get("deterministic_local_evaluation_only"))
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)


if __name__ == "__main__":
    unittest.main()