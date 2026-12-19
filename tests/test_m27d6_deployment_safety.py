"""M27D.6 — live deployment safety corrections (local regression only)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from azure_deployment.acr_manifest import (
    build_acr_manifest_resolve_argv,
    build_acr_manifest_show_metadata_argv,
    resolution_from_manifest_and_metadata,
)
from azure_deployment.deploy_ops import (
    build_stage2_application_commands,
    evaluate_easy_auth_probe,
)

REPO = Path(__file__).resolve().parents[1]
ACCEPTED_AMD64 = "sha256:a626be906194d417aac005081343ae0db924d891d2105c8d141d95119143d813"
ACCEPTED_CONFIG = "sha256:b07fc5c9b457eab486cbbc0a804b3493ac6b462f6a8e4518f6d0a1bb651e87d8"


class AcrManifestCliTests(unittest.TestCase):
    def test_manifest_show_uses_registry_and_name_flags(self) -> None:
        argv = build_acr_manifest_resolve_argv(
            registry_name="novam28demo",
            repository="nova-agent-workload",
            tag="m27-deploy-eddbc97",
        )
        self.assertEqual(
            argv,
            [
                "az",
                "acr",
                "manifest",
                "show",
                "--registry",
                "novam28demo",
                "--name",
                "nova-agent-workload:m27-deploy-eddbc97",
                "-o",
                "json",
            ],
        )
        meta = build_acr_manifest_show_metadata_argv(
            registry_name="novam28demo",
            repository="nova-agent-workload",
            tag="m27-deploy-eddbc97",
        )
        self.assertIn("show-metadata", meta)
        self.assertIn("--registry", meta)
        self.assertIn("--name", meta)

    def test_metadata_supplies_digest_when_show_omits_top_level_digest(self) -> None:
        show_payload = {
            "mediaType": "application/vnd.oci.image.index.v1+json",
            "manifests": [
                {
                    "digest": ACCEPTED_AMD64,
                    "platform": {"architecture": "amd64", "os": "linux"},
                }
            ],
        }
        metadata_payload = {"digest": ACCEPTED_AMD64}
        resolution = resolution_from_manifest_and_metadata(
            json.dumps(show_payload),
            json.dumps(metadata_payload),
            repository="nova-agent-workload",
            tag="m27-deploy-eddbc97",
            expected_linux_amd64_manifest_digest=ACCEPTED_AMD64,
        )
        self.assertEqual(ACCEPTED_AMD64, resolution.linux_amd64_manifest_digest)
        self.assertEqual(ACCEPTED_AMD64, resolution.oci_index_digest)


class Stage2SequencingTests(unittest.TestCase):
    def test_stage2_plans_private_before_ingress(self) -> None:
        plans = build_stage2_application_commands(
            resource_group="rg-nova-m28-m27-demo-uksouth",
            environment_name="m27-demo",
            container_image_digest_ref="novam28.azurecr.io/nova-agent-workload@sha256:abc",
            build_id="eddbc97",
            user_assigned_identity_id="/subscriptions/x/resourceGroups/y/providers/Microsoft.ManagedIdentity/userAssignedIdentities/z",
            acr_login_server="novam28.azurecr.io",
            managed_environment_id="/subscriptions/x/resourceGroups/y/providers/Microsoft.App/managedEnvironments/env",
            entra_tenant_id="22222222-2222-2222-2222-222222222222",
            entra_client_id="33333333-3333-3333-3333-333333333333",
            deployment_id="DEPLOY-M27-001",
        )
        self.assertEqual(
            [p.step for p in plans],
            ["stage2_create_private", "easy_auth_probe", "stage2_enable_external_ingress"],
        )
        private_params = " ".join(plans[0].argv)
        ingress_params = " ".join(plans[2].argv)
        self.assertIn("enableExternalIngress=false", private_params)
        self.assertIn("enableExternalIngress=true", ingress_params)

    def test_easy_auth_probe_requires_return401(self) -> None:
        self.assertEqual([], evaluate_easy_auth_probe('{"platform":{"enabled":true},"globalValidation":{"unauthenticatedClientAction":"Return401"},"httpSettings":{"requireHttps":true}}'))
        self.assertIn(
            "EASY_AUTH_NOT_RETURN401",
            evaluate_easy_auth_probe('{"platform":{"enabled":true},"globalValidation":{"unauthenticatedClientAction":"RedirectToLoginPage"}}'),
        )


class AzureDeployScriptTests(unittest.TestCase):
    def test_deploy_script_surfaces_python_report_on_nonzero_exit(self) -> None:
        script = REPO / "scripts" / "azure-deploy.sh"
        text = script.read_text(encoding="utf-8")
        self.assertIn("capture_deploy_ops", text)
        self.assertIn("set +e", text)
        self.assertIn('cat "${tmp}"', text)

if __name__ == "__main__":
    unittest.main()