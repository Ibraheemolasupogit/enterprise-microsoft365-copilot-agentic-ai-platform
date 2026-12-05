"""M25 Azure deployment preflight and fail-closed authorisation tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from azure_deployment.gate import evaluate_deployment_preflight_gate
from azure_deployment.preflight import run_preflight

REPO = Path(__file__).resolve().parents[1]


def _synthetic_authenticated_preflight(*, quota_verified: bool = False, write_evidenced: bool = False) -> dict:
    return {
        "milestone": "M25",
        "synthetic": True,
        "read_only_preflight": True,
        "azure_cli": {"available": True, "version": "2.93.0"},
        "authentication_verified": True,
        "subscription_access_verified": True,
        "regional_service_availability_verified": True,
        "regional_quota_and_capacity_verified": quota_verified,
        "offline_architectural_assessment_only": False,
        "required_provider_status_established": True,
        "container_apps_regional": {"uksouth_container_apps_available": True},
        "permissions": {
            "deployment_read_list_permissions_verified": True,
            "deployment_write_permissions_evidenced": write_evidenced,
        },
        "quotas": {
            "uksouth_quota_api_verified": quota_verified,
            "capacity_available_for_nova_managed_environment": quota_verified,
        },
        "blockers": [] if quota_verified else ["REGIONAL_QUOTA_API_UNVERIFIED"],
    }


class M25PreflightTests(unittest.TestCase):
    def test_preflight_is_read_only(self) -> None:
        evidence = run_preflight()
        self.assertTrue(evidence.get("read_only_preflight"))
        self.assertEqual(evidence.get("mutations_performed"), [])

    def test_gate_denies_cloud_authorisation(self) -> None:
        gate = evaluate_deployment_preflight_gate()
        self.assertFalse(gate["cloud_provisioning_authorised"])
        self.assertFalse(gate["native_production_deployment_authorised"])
        self.assertFalse(gate["provisioning_readiness"]["human_provisioning_authorisation"])

    def test_gate_preserves_m24_milestone_count(self) -> None:
        gate = evaluate_deployment_preflight_gate()
        self.assertEqual(gate["programme_milestones_local_complete"], 24)
        self.assertTrue(gate["m24_historical_completion_preserved"])

    def test_sanitised_preflight_no_raw_subscription_uuid(self) -> None:
        evidence = run_preflight()
        text = json.dumps(evidence)
        import re

        uuids = re.findall(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            text,
            flags=re.I,
        )
        self.assertEqual(uuids, [])
        self.assertNotIn("@", text)
        self.assertNotIn("onmicrosoft.com", text.lower())

    def test_offline_skip_does_not_claim_live_regional_feasibility(self) -> None:
        gate = evaluate_deployment_preflight_gate(skip_live_preflight=True)
        self.assertFalse(gate["acceptance_criteria"]["regional_deployment_feasibility_established"])

    def test_live_preflight_regional_when_authenticated(self) -> None:
        evidence = run_preflight()
        if not evidence.get("authentication_verified"):
            self.skipTest("Azure authentication unavailable in this environment")
        self.assertTrue(evidence.get("regional_service_availability_verified"))
        self.assertTrue(evidence.get("quotas", {}).get("uksouth_quota_api_verified"))

    def test_provisioning_not_ready_when_quota_missing(self) -> None:
        gate = evaluate_deployment_preflight_gate(preflight=_synthetic_authenticated_preflight(quota_verified=False))
        self.assertFalse(gate["cloud_provisioning_readiness"])
        self.assertIn("REGIONAL_QUOTA_HEADROOM_UNVERIFIED", gate["unresolved_deployment_blockers"])

    def test_provisioning_not_ready_without_write_evidence_even_if_quota_ok(self) -> None:
        gate = evaluate_deployment_preflight_gate(preflight=_synthetic_authenticated_preflight(quota_verified=True))
        self.assertFalse(gate["cloud_provisioning_readiness"])
        self.assertIn("DEPLOYMENT_WRITE_NOT_EVIDENCED", gate["unresolved_deployment_blockers"])

    def test_assessment_can_pass_while_provisioning_not_ready(self) -> None:
        os.environ["NOVA_DELIVERY_REGRESSION_VERIFIED"] = "1"
        os.environ.setdefault("NOVA_A2A_DELEGATION_SIGNING_KEY", "SYNTHETIC-M25-PREFLIGHT-KEY")
        gate = evaluate_deployment_preflight_gate()
        if not gate["acceptance_criteria"].get("azure_authentication_verified"):
            self.skipTest("Azure authentication unavailable in this environment")
        self.assertTrue(gate["m25_assessment_complete"])
        self.assertFalse(gate["cloud_provisioning_readiness"])
        self.assertGreater(len(gate["unresolved_deployment_blockers"]), 0)

    def test_cli_exit_code_matches_gate(self) -> None:
        env = {**dict(__import__("os").environ), "PYTHONPATH": str(REPO)}
        proc = subprocess.run([sys.executable, "-m", "azure_deployment"], cwd=REPO, env=env, capture_output=True, text=True)
        gate_path = REPO / "azure_deployment/output/deployment_preflight_gate.json"
        self.assertTrue(gate_path.is_file())
        gate = json.loads(gate_path.read_text(encoding="utf-8"))
        expected = 0 if gate["m25_deployment_preflight_gate_passed"] else 1
        self.assertEqual(proc.returncode, expected, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()