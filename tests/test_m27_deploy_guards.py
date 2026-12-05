from __future__ import annotations

import unittest

from azure_deployment.deploy_guards import evaluate_deploy_guards, expected_resource_group


class M27DeployGuardTests(unittest.TestCase):
    def test_preview_allowed_without_provisioning_authorisation(self) -> None:
        out = evaluate_deploy_guards(
            mode="preview",
            subscription_id="11111111-1111-1111-1111-111111111111",
            region="uksouth",
            environment_name="m27-demo",
            deployment_id="DEPLOY-M27-001",
            provisioning_authorised=False,
        )
        self.assertNotIn("PROVISIONING_NOT_AUTHORISED", out["failures"])

    def test_foundation_permitted_when_authorised(self) -> None:
        out = evaluate_deploy_guards(
            mode="foundation",
            subscription_id="11111111-1111-1111-1111-111111111111",
            region="uksouth",
            environment_name="m27-demo",
            deployment_id="DEPLOY-M27-001",
            provisioning_authorised=True,
        )
        self.assertEqual(out["failures"], [])
        self.assertTrue(out["cloud_mutation_permitted"])

    def test_resource_group_derivation(self) -> None:
        self.assertEqual(
            expected_resource_group("m27-demo", "uksouth"),
            "rg-nova-m28-m27-demo-uksouth",
        )


if __name__ == "__main__":
    unittest.main()