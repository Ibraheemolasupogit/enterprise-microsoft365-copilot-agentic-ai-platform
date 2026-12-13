"""M28A.5 deployment operations hardening — negative controls and gate behaviour."""

from __future__ import annotations

import json
import os
import secrets
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from azure_deployment.acr_manifest import (
    evaluate_acr_publication_acceptance,
    evaluate_manifest_show_payload,
    merge_platform_manifest_config,
    resolution_from_stdout,
)
from azure_deployment.deploy_guards import evaluate_deploy_guards
from azure_deployment.deploy_ops import execute_stage2_deployment, execute_plan
from azure_deployment.deployment_authorisation import evaluate_deployment_authorisation
from azure_deployment.secret_redaction import redact_argv, redact_text

REPO = Path(__file__).resolve().parents[1]
ACCEPTED_AMD64 = "sha256:a626be906194d417aac005081343ae0db924d891d2105c8d141d95119143d813"
ACCEPTED_CONFIG = "sha256:b07fc5c9b457eab486cbbc0a804b3493ac6b462f6a8e4518f6d0a1bb651e87d8"


def _synthetic_redact_material(label: str) -> str:
    """Runtime-only test material (not committed as static high-entropy secrets)."""
    return f"NOVA-UNIT-REDACT-{label}-{secrets.token_hex(8)}"


def _set_valid_live_window() -> None:
    now = datetime.now(timezone.utc)
    os.environ["NOVA_ENFORCE_DEPLOYMENT_WINDOW"] = "1"
    os.environ["NOVA_DEPLOYMENT_STARTED_AT"] = (now - timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    os.environ["NOVA_DEPLOYMENT_EXPIRES_AT"] = (now + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")


class SecretLeakageTests(unittest.TestCase):
    def test_argv_and_output_redact_sentinel_secrets(self) -> None:
        sentinel_secret = _synthetic_redact_material("entra")
        sentinel_signing = _synthetic_redact_material("signing")
        argv = [
            "az",
            "deployment",
            "group",
            "create",
            "--parameters",
            json.dumps(
                {
                    "entraClientSecret": {"value": sentinel_secret},
                    "delegationSigningKey": {"value": sentinel_signing},
                }
            ),
        ]
        redacted = redact_argv(argv, [sentinel_secret, sentinel_signing])
        joined = " ".join(redacted)
        self.assertNotIn(sentinel_secret, joined)
        self.assertNotIn(sentinel_signing, joined)
        stderr = f"error while processing {sentinel_secret}"
        self.assertNotIn(sentinel_secret, redact_text(stderr, [sentinel_secret]))

    def test_execute_stage2_report_never_includes_sentinel_secret(self) -> None:
        sentinel_secret = _synthetic_redact_material("entra")
        sentinel_signing = _synthetic_redact_material("signing")
        env = dict(os.environ)
        try:
            os.environ["NOVA_CLOUD_PROVISIONING_AUTHORISED"] = "1"
            os.environ["NOVA_M27A_HARD_STOP"] = "1"
            os.environ["NOVA_AZURE_LIVE_MUTATIONS"] = "0"
            os.environ["NOVA_EXPECTED_SUBSCRIPTION_ID"] = "11111111-1111-1111-1111-111111111111"
            os.environ["NOVA_ENTRA_CLIENT_SECRET"] = sentinel_secret
            os.environ["NOVA_A2A_DELEGATION_SIGNING_KEY"] = sentinel_signing
            os.environ["NOVA_ENTRA_TENANT_ID"] = "22222222-2222-2222-2222-222222222222"
            os.environ["NOVA_ENTRA_CLIENT_ID"] = "33333333-3333-3333-3333-333333333333"
            report = execute_stage2_deployment(
                {
                    "subscription_id": "11111111-1111-1111-1111-111111111111",
                    "region": "uksouth",
                    "environment_name": "m27-demo",
                    "deployment_id": "DEPLOY-M28-001",
                }
            )
            blob = json.dumps(report)
            self.assertNotIn(sentinel_secret, blob)
            self.assertNotIn(sentinel_signing, blob)
        finally:
            os.environ.clear()
            os.environ.update(env)


class AcrManifestTests(unittest.TestCase):
    def test_exact_tag_amd64_manifest_mismatch_rejected(self) -> None:
        payload = {
            "mediaType": "application/vnd.oci.image.index.v1+json",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            "manifests": [
                {
                    "digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
                    "platform": {"architecture": "amd64", "os": "linux"},
                }
            ],
        }
        resolution = evaluate_manifest_show_payload(
            payload,
            repository="nova-agent-workload",
            tag="m27-deploy-eddbc97",
            expected_linux_amd64_manifest_digest=ACCEPTED_AMD64,
        )
        self.assertEqual("MANIFEST_AMD64_DIGEST_MISMATCH", resolution.failure_reason)

    def test_ambiguous_manifest_rejected(self) -> None:
        payload = {
            "manifests": [
                {
                    "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111",
                    "platform": {"architecture": "amd64", "os": "linux"},
                },
                {
                    "digest": "sha256:2222222222222222222222222222222222222222222222222222222222222222",
                    "platform": {"architecture": "amd64", "os": "linux"},
                },
            ]
        }
        resolution = evaluate_manifest_show_payload(
            payload, repository="nova-agent-workload", tag="ambiguous"
        )
        self.assertEqual("MANIFEST_AMBIGUOUS_FOR_AMD64", resolution.failure_reason)

    def test_publication_rejects_tag_without_expected_digests(self) -> None:
        payload = {
            "mediaType": "application/vnd.docker.distribution.manifest.v2+json",
            "digest": ACCEPTED_AMD64,
            "config": {"digest": ACCEPTED_CONFIG},
        }
        resolution = evaluate_manifest_show_payload(
            payload,
            repository="nova-agent-workload",
            tag="m27-deploy-eddbc97",
        )
        self.assertEqual(
            "ACCEPTED_AMD64_MANIFEST_DIGEST_NOT_CONFIGURED",
            evaluate_acr_publication_acceptance(resolution, expected_linux_amd64_manifest_digest=None, expected_configuration_digest=ACCEPTED_CONFIG),
        )

    def test_index_requires_platform_manifest_for_config_digest(self) -> None:
        index_payload = {
            "mediaType": "application/vnd.oci.image.index.v1+json",
            "digest": ACCEPTED_AMD64,
            "manifests": [
                {
                    "digest": ACCEPTED_AMD64,
                    "platform": {"architecture": "amd64", "os": "linux"},
                }
            ],
        }
        resolution = evaluate_manifest_show_payload(
            index_payload,
            repository="nova-agent-workload",
            tag="m27-deploy-eddbc97",
            expected_configuration_digest=ACCEPTED_CONFIG,
        )
        self.assertEqual("MANIFEST_CONFIG_DIGEST_ABSENT_ON_INDEX", resolution.failure_reason)
        platform_payload = {
            "mediaType": "application/vnd.docker.distribution.manifest.v2+json",
            "digest": ACCEPTED_AMD64,
            "config": {"digest": ACCEPTED_CONFIG},
        }
        merged = merge_platform_manifest_config(resolution, platform_payload)
        self.assertIsNone(
            evaluate_acr_publication_acceptance(
                merged,
                expected_linux_amd64_manifest_digest=ACCEPTED_AMD64,
                expected_configuration_digest=ACCEPTED_CONFIG,
            )
        )

    def test_resolution_from_stdout_accepts_accepted_candidate_digest(self) -> None:
        stdout = json.dumps(
            {
                "mediaType": "application/vnd.oci.image.index.v1+json",
                "digest": ACCEPTED_AMD64,
                "manifests": [
                    {
                        "digest": ACCEPTED_AMD64,
                        "platform": {"architecture": "amd64", "os": "linux"},
                    }
                ],
                "config": {"digest": ACCEPTED_CONFIG},
            }
        )
        resolution = resolution_from_stdout(
            stdout,
            repository="nova-agent-workload",
            tag="m27-deploy-eddbc97",
            expected_linux_amd64_manifest_digest=ACCEPTED_AMD64,
            expected_configuration_digest=ACCEPTED_CONFIG,
        )
        self.assertIsNone(resolution.failure_reason)
        self.assertIsNone(
            evaluate_acr_publication_acceptance(
                resolution,
                expected_linux_amd64_manifest_digest=ACCEPTED_AMD64,
                expected_configuration_digest=ACCEPTED_CONFIG,
            )
        )


class DeploymentAuthorisationTests(unittest.TestCase):
    def test_expired_authorisation_blocks_foundation_when_enforced(self) -> None:
        env = dict(os.environ)
        try:
            os.environ["NOVA_ENFORCE_DEPLOYMENT_WINDOW"] = "1"
            guard_late = evaluate_deploy_guards(
                mode="foundation",
                subscription_id="11111111-1111-1111-1111-111111111111",
                region="uksouth",
                environment_name="m27-demo",
                deployment_id="DEPLOY-M28-001",
                provisioning_authorised=True,
                deployment_started_at_utc="2026-12-12T16:02:31Z",
                deployment_expires_at_utc="2026-12-12T20:02:31Z",
            )
            self.assertIn("DEPLOYMENT_AUTHORISATION_EXPIRED", guard_late["failures"])
        finally:
            os.environ.clear()
            os.environ.update(env)

    def test_live_foundation_blocked_without_window_enforcement(self) -> None:
        env = dict(os.environ)
        try:
            os.environ["NOVA_CLOUD_PROVISIONING_AUTHORISED"] = "1"
            os.environ["NOVA_AZURE_LIVE_MUTATIONS"] = "1"
            os.environ["NOVA_M27A_HARD_STOP"] = "0"
            _set_valid_live_window()
            os.environ.pop("NOVA_ENFORCE_DEPLOYMENT_WINDOW", None)
            guard = evaluate_deploy_guards(
                mode="foundation",
                subscription_id="11111111-1111-1111-1111-111111111111",
                region="uksouth",
                environment_name="m27-demo",
                deployment_id="DEPLOY-M28-001",
                provisioning_authorised=True,
            )
            self.assertIn("DEPLOYMENT_WINDOW_ENFORCEMENT_DISABLED", guard["failures"])
        finally:
            os.environ.clear()
            os.environ.update(env)

    def test_window_duration_over_four_hours_rejected_for_live(self) -> None:
        started = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
        expires = started + timedelta(hours=5)
        window = evaluate_deployment_authorisation(
            mode="foundation",
            started_at_utc=started.strftime("%Y-%m-%dT%H:%M:%SZ"),
            expires_at_utc=expires.strftime("%Y-%m-%dT%H:%M:%SZ"),
            now_utc=started + timedelta(minutes=10),
            live_mutations=True,
            enforce_window=True,
        )
        self.assertIn("DEPLOYMENT_WINDOW_DURATION_EXCEEDS_LIMIT", window["failures"])

    def test_malformed_timestamp_rejected_for_live(self) -> None:
        window = evaluate_deployment_authorisation(
            mode="publish-image",
            started_at_utc="not-a-timestamp",
            expires_at_utc="2026-12-12T20:00:00Z",
            live_mutations=True,
            enforce_window=True,
        )
        self.assertIn("DEPLOYMENT_WINDOW_START_MALFORMED", window["failures"])

    def test_future_start_rejected_for_live(self) -> None:
        now = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
        window = evaluate_deployment_authorisation(
            mode="deploy-app",
            started_at_utc=(now + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            expires_at_utc=(now + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            now_utc=now,
            live_mutations=True,
            enforce_window=True,
        )
        self.assertIn("DEPLOYMENT_WINDOW_NOT_YET_ACTIVE", window["failures"])

    def test_preview_allowed_without_window(self) -> None:
        guard = evaluate_deploy_guards(
            mode="preview",
            subscription_id="11111111-1111-1111-1111-111111111111",
            region="uksouth",
            environment_name="m27-demo",
            deployment_id="DEPLOY-M28-001",
            provisioning_authorised=False,
        )
        self.assertEqual([], guard["failures"])

    def test_teardown_allowed_when_expired(self) -> None:
        started = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
        expires = started + timedelta(hours=4)
        window = evaluate_deployment_authorisation(
            mode="teardown",
            started_at_utc=started.strftime("%Y-%m-%dT%H:%M:%SZ"),
            expires_at_utc=expires.strftime("%Y-%m-%dT%H:%M:%SZ"),
            now_utc=expires + timedelta(hours=2),
            live_mutations=True,
            enforce_window=True,
        )
        self.assertEqual([], window["failures"])


class WorkflowSyntaxTests(unittest.TestCase):
    def test_workflow_uses_diagnostic_bundle_not_exclude_paths(self) -> None:
        text = (REPO / ".github/workflows/container-assurance-amd64.yml").read_text(encoding="utf-8")
        self.assertIn("diagnostic-bundle/", text)
        self.assertNotIn("exclude-paths:", text)

    def test_ci_script_traps_diagnostic_bundle_on_exit(self) -> None:
        text = (REPO / "scripts/ci-native-amd64-container-validation.sh").read_text(encoding="utf-8")
        self.assertIn("trap package_diagnostic_bundle EXIT", text)
        self.assertIn("--exclude 'deployment-candidate'", text)


if __name__ == "__main__":
    unittest.main()