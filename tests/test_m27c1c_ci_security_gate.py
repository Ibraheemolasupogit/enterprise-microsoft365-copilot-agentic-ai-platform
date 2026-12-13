"""M27C.1c — CI security gate fail-closed behaviour and deployment export preconditions."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from azure_deployment.ci_security_gate import (
    evaluate_deployment_security_gate,
    rollup_trivy_dockerfile_misconfigurations,
    rollup_trivy_image_vulnerabilities,
)

REPO = Path(__file__).resolve().parents[1]


class CISecurityGateTests(unittest.TestCase):
    def test_dockerfile_high_fail_status_breaches_gate_even_when_exit_zero(self) -> None:
        sample = {
            "Results": [
                {
                    "Misconfigurations": [
                        {
                            "ID": "DS-0017",
                            "Severity": "HIGH",
                            "Status": "FAIL",
                            "Title": "update without install",
                            "CauseMetadata": {"StartLine": 43},
                        }
                    ]
                }
            ]
        }
        path = Path(tempfile.mkdtemp()) / "trivy_dockerfile.json"
        path.write_text(json.dumps(sample), encoding="utf-8")
        docker_rollup = rollup_trivy_dockerfile_misconfigurations(path)
        gate = evaluate_deployment_security_gate(
            image_rollup={"unique_critical": 0, "fixable_unique_critical": 0, "fixable_unique_high": 0},
            dockerfile_rollup=docker_rollup,
            trivy_image_exit=0,
            trivy_dockerfile_exit=0,
            pip_audit_exit=0,
        )
        self.assertTrue(gate["deployment_threshold_breached"])
        self.assertIn("DOCKERFILE_HIGH_CRITICAL_MISCONFIG", gate["failure_reasons"])
        self.assertEqual(["DS-0017"], gate["dockerfile_unresolved_ids"])

    def test_fixable_high_image_cve_breaches_gate(self) -> None:
        sample = {
            "Results": [
                {
                    "Vulnerabilities": [
                        {
                            "VulnerabilityID": "CVE-2026-136270",
                            "Severity": "HIGH",
                            "FixedVersion": "2.41-12+deb13u6",
                        }
                    ]
                }
            ]
        }
        path = Path(tempfile.mkdtemp()) / "trivy_image.json"
        path.write_text(json.dumps(sample), encoding="utf-8")
        image_rollup = rollup_trivy_image_vulnerabilities(path)
        gate = evaluate_deployment_security_gate(
            image_rollup=image_rollup,
            dockerfile_rollup={"unresolved_high_critical_ids": []},
            trivy_image_exit=0,
            trivy_dockerfile_exit=0,
            pip_audit_exit=0,
        )
        self.assertIn("FIXABLE_HIGH_PRESENT", gate["failure_reasons"])

    def test_clean_rollups_do_not_breach_gate(self) -> None:
        gate = evaluate_deployment_security_gate(
            image_rollup={
                "unique_critical": 0,
                "fixable_unique_critical": 0,
                "fixable_unique_high": 0,
                "residual_high_cves": ["CVE-RESIDUAL"],
            },
            dockerfile_rollup={"unresolved_high_critical_ids": []},
            trivy_image_exit=0,
            trivy_dockerfile_exit=0,
            pip_audit_exit=0,
        )
        self.assertFalse(gate["deployment_threshold_breached"])


class DeploymentCandidateExportTests(unittest.TestCase):
    def test_export_script_requires_image_inspect(self) -> None:
        proc = subprocess.run(
            [
                "python3",
                str(REPO / "scripts/ci_export_deployment_candidate.py"),
                "--artifact-dir",
                tempfile.mkdtemp(),
                "--image-tag",
                "definitely-not-a-real-image:tag",
            ],
            cwd=REPO,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(2, proc.returncode)


class WorkflowStructureTests(unittest.TestCase):
    def test_native_amd64_workflow_declares_separate_deployment_artifact(self) -> None:
        text = (REPO / ".github/workflows/container-assurance-amd64.yml").read_text(encoding="utf-8")
        self.assertIn("m27-deployment-candidate-image", text)
        self.assertIn("retention-days: 7", text)
        self.assertIn("if: success()", text)
        self.assertIn("diagnostic-bundle/", text)
        self.assertNotIn("exclude-paths:", text)

    def test_validation_script_exports_only_after_validate_repo_success(self) -> None:
        text = (REPO / "scripts/ci-native-amd64-container-validation.sh").read_text(encoding="utf-8")
        export_idx = text.index("ci_export_deployment_candidate.py")
        validate_idx = text.index("validate-repo.sh")
        self.assertGreater(export_idx, validate_idx)
        self.assertIn('if [[ "${VALIDATE_EC}" -eq 0 ]]', text)


if __name__ == "__main__":
    unittest.main()