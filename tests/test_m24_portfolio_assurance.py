"""M24 portfolio assurance gate tests."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

from portfolio_assurance.gate import evaluate_portfolio_gate

REPO = Path(__file__).resolve().parents[1]


class M24PortfolioAssuranceTests(unittest.TestCase):
    def test_gate_evaluates(self) -> None:
        gate = evaluate_portfolio_gate()
        self.assertIn("portfolio_assurance_gate_passed", gate)
        self.assertFalse(gate["native_deployment_authorised"])

    def test_cli_exit_code_matches_gate(self) -> None:
        env = {**dict(__import__("os").environ), "PYTHONPATH": str(REPO)}
        proc = subprocess.run([sys.executable, "-m", "portfolio_assurance"], cwd=REPO, env=env, capture_output=True, text=True)
        gate_path = REPO / "portfolio_assurance/output/portfolio_assurance_gate.json"
        self.assertTrue(gate_path.is_file())
        gate = json.loads(gate_path.read_text(encoding="utf-8"))
        expected = 0 if gate["portfolio_assurance_gate_passed"] else 1
        self.assertEqual(proc.returncode, expected, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()