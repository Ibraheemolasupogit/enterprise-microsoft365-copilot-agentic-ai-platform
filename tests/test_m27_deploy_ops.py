from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from azure_deployment.deploy_ops import (
    build_publish_image_commands,
    build_stage1_foundation_commands,
    build_post_deploy_validation_commands,
    build_partial_stage1_cleanup_commands,
    execute_plan,
    execute_teardown,
    live_mutations_enabled,
)

REPO = Path(__file__).resolve().parents[1]
ACCEPTED_AMD64 = "sha256:a626be906194d417aac005081343ae0db924d891d2105c8d141d95119143d813"
ACCEPTED_CONFIG = "sha256:b07fc5c9b457eab486cbbc0a804b3493ac6b462f6a8e4518f6d0a1bb651e87d8"


def _set_valid_live_window() -> None:
    now = datetime.now(timezone.utc)
    os.environ["NOVA_ENFORCE_DEPLOYMENT_WINDOW"] = "1"
    os.environ["NOVA_DEPLOYMENT_STARTED_AT"] = (now - timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    os.environ["NOVA_DEPLOYMENT_EXPIRES_AT"] = (now + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")


class M27DeployOpsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._env = dict(os.environ)
        os.environ.pop("NOVA_AZURE_CLI_WRAPPER", None)
        os.environ["NOVA_M27A_HARD_STOP"] = "1"
        os.environ["NOVA_AZURE_LIVE_MUTATIONS"] = "0"
        os.environ["NOVA_CLOUD_PROVISIONING_AUTHORISED"] = "0"

    def tearDown(self) -> None:
        os.environ.clear()
        os.environ.update(self._env)

    def test_denied_without_authorisation(self) -> None:
        plans = build_stage1_foundation_commands(
            subscription_id="11111111-1111-1111-1111-111111111111",
            region="uksouth",
            environment_name="m27-demo",
            deployment_id="DEPLOY-M27-001",
        )
        report = execute_plan(
            plans,
            mode="foundation",
            guard_context={
                "subscription_id": "11111111-1111-1111-1111-111111111111",
                "region": "uksouth",
                "environment_name": "m27-demo",
                "deployment_id": "DEPLOY-M27-001",
            },
        )
        self.assertTrue(report.get("blocked") or report["guard"]["failures"])

    def test_authorised_plan_not_blocked(self) -> None:
        os.environ["NOVA_CLOUD_PROVISIONING_AUTHORISED"] = "1"
        plans = build_stage1_foundation_commands(
            subscription_id="11111111-1111-1111-1111-111111111111",
            region="uksouth",
            environment_name="m27-demo",
            deployment_id="DEPLOY-M27-001",
        )
        report = execute_plan(
            plans,
            mode="foundation",
            guard_context={
                "subscription_id": "11111111-1111-1111-1111-111111111111",
                "region": "uksouth",
                "environment_name": "m27-demo",
                "deployment_id": "DEPLOY-M27-001",
            },
        )
        self.assertFalse(report.get("blocked"))
        self.assertEqual(report["executed_count"], 0)
        self.assertEqual(report["steps"][0]["status"], "planned")

    def test_mock_az_executes_when_live_enabled(self) -> None:
        mock = REPO / "scripts" / "mock-az-cli.sh"
        log = Path(tempfile.mkdtemp()) / "mock-az.log"
        os.environ["NOVA_CLOUD_PROVISIONING_AUTHORISED"] = "1"
        os.environ["NOVA_AZURE_LIVE_MUTATIONS"] = "1"
        os.environ["NOVA_M27A_HARD_STOP"] = "0"
        _set_valid_live_window()
        os.environ["NOVA_AZURE_CLI_WRAPPER"] = str(mock)
        os.environ["NOVA_MOCK_AZ_LOG"] = str(log)
        self.assertTrue(live_mutations_enabled())
        plans = build_stage1_foundation_commands(
            subscription_id="11111111-1111-1111-1111-111111111111",
            region="uksouth",
            environment_name="m27-demo",
            deployment_id="DEPLOY-M27-001",
        )
        report = execute_plan(
            plans,
            mode="foundation",
            guard_context={
                "subscription_id": "11111111-1111-1111-1111-111111111111",
                "region": "uksouth",
                "environment_name": "m27-demo",
                "deployment_id": "DEPLOY-M27-001",
            },
        )
        self.assertFalse(report.get("blocked"))
        self.assertGreater(report["executed_count"], 0)
        self.assertTrue(log.is_file())

    def test_teardown_dry_run_includes_plans(self) -> None:
        inventory = [
            {
                "name": "ca-nova",
                "type": "Microsoft.App/containerApps",
                "tags": {
                    "deployment_id": "DEPLOY-M27-001",
                    "programme": "enterprise-microsoft365-copilot-agentic-ai-platform",
                    "teardown_planned": "M28",
                },
            }
        ]
        out = execute_teardown(
            resource_group="rg-nova-m28-m27-demo-uksouth",
            deployment_id="DEPLOY-M27-001",
            subscription_id="11111111-1111-1111-1111-111111111111",
            inventory=inventory,
            confirm=False,
            dry_run=True,
        )
        self.assertTrue(out.get("dry_run"))
        self.assertIn("plans", out)

    def test_publish_image_mock_executes_when_live_enabled(self) -> None:
        mock_az = REPO / "scripts" / "mock-az-cli.sh"
        mock_docker = REPO / "scripts" / "mock-docker-cli.sh"
        az_log = Path(tempfile.mkdtemp()) / "mock-az.log"
        docker_log = Path(tempfile.mkdtemp()) / "mock-docker.log"
        os.environ["NOVA_CLOUD_PROVISIONING_AUTHORISED"] = "1"
        os.environ["NOVA_AZURE_LIVE_MUTATIONS"] = "1"
        os.environ["NOVA_M27A_HARD_STOP"] = "0"
        _set_valid_live_window()
        os.environ["NOVA_ACCEPTED_AMD64_MANIFEST_DIGEST"] = ACCEPTED_AMD64
        os.environ["NOVA_ACCEPTED_IMAGE_CONFIG_DIGEST"] = ACCEPTED_CONFIG
        os.environ["NOVA_ACR_LOGIN_SERVER"] = "novam28m27demo.azurecr.io"
        os.environ["NOVA_AZURE_CLI_WRAPPER"] = str(mock_az)
        os.environ["NOVA_MOCK_AZ_LOG"] = str(az_log)
        os.environ["NOVA_MOCK_DOCKER_LOG"] = str(docker_log)
        os.environ["NOVA_DOCKER_CLI"] = str(mock_docker)
        plans = build_publish_image_commands(
            acr_login_server="novam28m27demo.azurecr.io",
            local_image="nova-agent-workload:local",
        )
        report = execute_plan(
            plans,
            mode="publish-image",
            guard_context={
                "subscription_id": "11111111-1111-1111-1111-111111111111",
                "region": "uksouth",
                "environment_name": "m27-demo",
                "deployment_id": "DEPLOY-M27-001",
            },
        )
        self.assertFalse(report.get("blocked"))
        self.assertEqual(report["executed_count"], len(plans))
        os.environ["NOVA_ACR_PUBLISH_TAG"] = "m27-hardened"
        digest_step = next(s for s in report["steps"] if s["step"] == "acr_manifest_resolve")
        self.assertEqual(digest_step["status"], "ok")

    def test_post_deploy_validation_planned_when_guards_pass(self) -> None:
        os.environ["NOVA_CLOUD_PROVISIONING_AUTHORISED"] = "1"
        plans = build_post_deploy_validation_commands(
            resource_group="rg-nova-m28-m27-demo-uksouth",
            app_name="ca-nova-m28-m27-demo",
        )
        report = execute_plan(
            plans,
            mode="validate",
            guard_context={
                "subscription_id": "11111111-1111-1111-1111-111111111111",
                "region": "uksouth",
                "environment_name": "m27-demo",
                "deployment_id": "DEPLOY-M27-001",
            },
        )
        self.assertFalse(report.get("blocked"))
        self.assertEqual(report["steps"][0]["status"], "planned")

    def test_deploy_script_denied_without_auth(self) -> None:
        proc = subprocess.run(
            ["bash", str(REPO / "scripts/azure-deploy.sh")],
            cwd=REPO,
            env={**os.environ, "NOVA_DEPLOY_MODE": "foundation", "NOVA_DEPLOYMENT_ID": "DEPLOY-M27-001"},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 3)


if __name__ == "__main__":
    unittest.main()