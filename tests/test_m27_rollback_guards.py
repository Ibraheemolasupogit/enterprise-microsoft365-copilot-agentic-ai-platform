from __future__ import annotations

import unittest

from azure_deployment.rollback_guards import evaluate_rollback_guards


class M27RollbackGuardTests(unittest.TestCase):
    def test_blocks_placeholder_image(self) -> None:
        out = evaluate_rollback_guards(
            container_app_name="ca-nova-m28-m27-demo-agent",
            target_revision_name="nova-hardened--rev1",
            target_revision_image="mcr.microsoft.com/azuredocs/containerapps-helloworld:latest",
            easy_auth_enabled_on_target=True,
            deployment_id="DEPLOY-M27-001",
        )
        self.assertIn("INSECURE_PLACEHOLDER_IMAGE", out["failures"])

    def test_permits_secured_revision(self) -> None:
        out = evaluate_rollback_guards(
            container_app_name="ca-nova-m28-m27-demo-agent",
            target_revision_name="nova-hardened--rev2",
            target_revision_image="novam28m27demo.azurecr.io/nova-agent-workload@sha256:abcd",
            easy_auth_enabled_on_target=True,
            deployment_id="DEPLOY-M27-001",
        )
        self.assertTrue(out["rollback_permitted"])


if __name__ == "__main__":
    unittest.main()