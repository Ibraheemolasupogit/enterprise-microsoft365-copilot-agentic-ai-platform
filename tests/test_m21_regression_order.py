"""Lightweight regression-order probe — replaces expensive nested full-suite audit."""

from __future__ import annotations

import os
import secrets
import subprocess
import sys
import unittest
from pathlib import Path

from tests.m20_test_hygiene import reset_after_m20_tests

REPO = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def _isolated_subprocess_env(signing_key: str) -> dict[str, str]:
    """Avoid inheriting isolation env keys from earlier tests (root cause of order failures)."""
    reset_after_m20_tests()
    base = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": os.environ.get("HOME", ""),
        "LANG": os.environ.get("LANG", "C.UTF-8"),
        "PYTHONPATH": str(REPO),
        "NOVA_A2A_DELEGATION_SIGNING_KEY": signing_key,
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    return {k: v for k, v in base.items() if v}


class M21RegressionOrderTests(unittest.TestCase):
    def test_focused_suite_after_security_assurance(self) -> None:
        signing_key = f"SYNTHETIC-EPHEMERAL-{secrets.token_hex(16)}"
        env = _isolated_subprocess_env(signing_key)
        sec = subprocess.run(
            [PYTHON, "-m", "security_assurance"],
            cwd=REPO,
            env=env,
            capture_output=True,
            text=True,
            timeout=600,
        )
        self.assertEqual(sec.returncode, 0, sec.stdout + "\n" + sec.stderr)
        reset_after_m20_tests()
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
            timeout=600,
        )
        self.assertEqual(focused.returncode, 0, f"focused suite failed: stdout/stderr not captured in -q mode")


if __name__ == "__main__":
    unittest.main()