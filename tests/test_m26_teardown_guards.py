from __future__ import annotations

import unittest

from azure_deployment.m26_teardown_guards import evaluate_teardown_guards


class M26TeardownGuardTests(unittest.TestCase):
    def test_rejects_wrong_resource_group(self) -> None:
        out = evaluate_teardown_guards(
            deployment_id="DEPLOY-M27-001",
            subscription_id="11111111-1111-1111-1111-111111111111",
            resource_group="rg-other",
        )
        self.assertIn("RESOURCE_GROUP_PATTERN_MISMATCH", out["failures"])

    def test_mock_inventory_dry_run(self) -> None:
        out = evaluate_teardown_guards(
            deployment_id="DEPLOY-M27-001",
            subscription_id="11111111-1111-1111-1111-111111111111",
            resource_group="rg-nova-m28-m27-demo-uksouth",
            mock_inventory=[
                {
                    "name": "ca-nova",
                    "type": "Microsoft.App/containerApps",
                    "tags": {
                        "programme": "enterprise-microsoft365-copilot-agentic-ai-platform",
                        "teardown_planned": "M28",
                        "deployment_id": "DEPLOY-M27-001",
                    },
                },
            ],
        )
        self.assertTrue(out["dry_run"])
        self.assertFalse(out["destructive_executed"])
        self.assertEqual(out["failures"], [])


if __name__ == "__main__":
    unittest.main()