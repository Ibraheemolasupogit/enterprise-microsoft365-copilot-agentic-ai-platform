"""Lightweight regression-order probe — replaces expensive nested full-suite audit."""

from __future__ import annotations

import secrets
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


class M21RegressionOrderTests(unittest.TestCase):
    def test_focused_suite_after_security_assurance(self) -> None:
        signing_key = f"SYNTHETIC-EPHEMERAL-{secrets.token_hex(16)}"
        env = {
            **dict(__import__("os").environ),
            "PYTHONPATH": str(REPO),
            "NOVA_A2A_DELEGATION_SIGNING_KEY": signing_key,
        }
        sec = subprocess.run([PYTHON, "-m", "security_assurance"], cwd=REPO, env=env, capture_output=True, text=True)
        self.assertEqual(sec.returncode, 0, sec.stderr)
        focused = subprocess.run(
            [
                PYTHON,
                "-m",
                "unittest",
                "tests.test_m21_platform_alm",
                "tests.test_m20_runtime_isolation",
                "tests.test_m20_a2a_reliability",
                "-q",
            ],
            cwd=REPO,
            env=env,
        )
        self.assertEqual(focused.returncode, 0)


if __name__ == "__main__":
    unittest.main()