"""M27 Azure deployment operations — guarded command construction and execution."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

from azure_deployment.acr_manifest import (
    AcrManifestResolution,
    build_acr_manifest_resolve_argv,
    build_acr_manifest_show_by_digest_argv,
    build_acr_manifest_show_metadata_argv,
    build_acr_manifest_show_metadata_by_digest_argv,
    evaluate_acr_publication_acceptance,
    merge_platform_manifest_config,
    resolution_from_manifest_and_metadata,
)
from azure_deployment.deployment_authorisation import live_deployment_window_failures
from azure_deployment.deploy_guards import evaluate_deploy_guards, expected_resource_group
from azure_deployment.secret_redaction import collect_sentinel_secrets, redact_argv, redact_text
from extensions.paths import REPO_ROOT


def _naming_prefix(environment_name: str) -> str:
    return f"nova-m28-{environment_name}"


@dataclass
class CommandPlan:
    step: str
    argv: list[str]
    description: str


def build_stage1_foundation_commands(
    *,
    subscription_id: str,
    region: str,
    environment_name: str,
    deployment_id: str,
    bicep_root: Path | None = None,
) -> list[CommandPlan]:
    root = bicep_root or REPO_ROOT / "infrastructure" / "bicep"
    template = root / "stage1-foundation.bicep"
    deployment_name = f"nova-stage1-{deployment_id}".lower()[:60]
    return [
        CommandPlan(
            step="subscription_set",
            argv=["az", "account", "set", "--subscription", subscription_id],
            description="Set active subscription",
        ),
        CommandPlan(
            step="stage1_create",
            argv=[
                "az",
                "deployment",
                "sub",
                "create",
                "--location",
                region,
                "--name",
                deployment_name,
                "--template-file",
                str(template),
                "--parameters",
                f"environmentName={environment_name}",
                f"location={region}",
                f"deploymentId={deployment_id}",
                f"expectedSubscriptionId={subscription_id}",
            ],
            description="Provision foundation (RG, ACR, MI, CAE, Log Analytics, AcrPull)",
        ),
    ]


def build_publish_image_commands(
    *,
    acr_login_server: str,
    local_image: str,
    image_name: str = "nova-agent-workload",
    image_tag: str = "m27-hardened",
) -> list[CommandPlan]:
    registry_name = acr_login_server.split(".")[0]
    remote = f"{acr_login_server}/{image_name}:{image_tag}"
    return [
        CommandPlan(
            step="acr_login",
            argv=["az", "acr", "login", "--name", acr_login_server.split(".")[0]],
            description="Authenticate Docker to ACR",
        ),
        CommandPlan(
            step="docker_tag",
            argv=["docker", "tag", local_image, remote],
            description="Tag local image for ACR",
        ),
        CommandPlan(
            step="docker_push",
            argv=["docker", "push", remote],
            description="Push image to ACR",
        ),
        CommandPlan(
            step="acr_manifest_resolve",
            argv=build_acr_manifest_resolve_argv(
                registry_name=registry_name,
                repository=image_name,
                tag=image_tag,
            ),
            description="Resolve exact-tag linux/amd64 registry manifest digest",
        ),
    ]


def evaluate_easy_auth_probe(stdout: str) -> list[str]:
    """Fail closed until Easy Auth is enabled with Return401 before public ingress is used."""
    try:
        payload = json.loads(stdout or "{}")
    except json.JSONDecodeError:
        return ["EASY_AUTH_PROBE_INVALID_JSON"]
    if not isinstance(payload, dict):
        return ["EASY_AUTH_PROBE_INVALID_JSON"]
    failures: list[str] = []
    if not (payload.get("platform") or {}).get("enabled"):
        failures.append("EASY_AUTH_NOT_ENABLED")
    action = (payload.get("globalValidation") or {}).get("unauthenticatedClientAction")
    if action != "Return401":
        failures.append("EASY_AUTH_NOT_RETURN401")
    if (payload.get("httpSettings") or {}).get("requireHttps") is False:
        failures.append("EASY_AUTH_HTTPS_NOT_REQUIRED")
    return failures


def build_stage2_application_commands(
    *,
    resource_group: str,
    environment_name: str,
    container_image_digest_ref: str,
    build_id: str,
    user_assigned_identity_id: str,
    acr_login_server: str,
    managed_environment_id: str,
    entra_tenant_id: str,
    entra_client_id: str,
    deployment_id: str,
    bicep_root: Path | None = None,
) -> list[CommandPlan]:
    """Stage 2 sequences private deploy → Easy Auth verification → external ingress."""
    root = bicep_root or REPO_ROOT / "infrastructure" / "bicep"
    template = root / "stage2-application.bicep"
    naming_prefix = _naming_prefix(environment_name)
    app_name = f"ca-{naming_prefix}-agent"
    deployment_private = f"nova-stage2-private-{deployment_id}".lower()[:60]
    deployment_ingress = f"nova-stage2-ingress-{deployment_id}".lower()[:60]
    inline_params_private = [
        f"namingPrefix={naming_prefix}",
        f"containerImage={container_image_digest_ref}",
        f"buildId={build_id}",
        f"userAssignedIdentityResourceId={user_assigned_identity_id}",
        f"acrLoginServer={acr_login_server}",
        f"managedEnvironmentId={managed_environment_id}",
        f"entraTenantId={entra_tenant_id}",
        f"entraClientId={entra_client_id}",
        "entraClientSecret=REDACTED",
        "delegationSigningKey=REDACTED",
        "enableExternalIngress=false",
    ]
    inline_params_public = [*inline_params_private[:-1], "enableExternalIngress=true"]
    return [
        CommandPlan(
            step="stage2_create_private",
            argv=[
                "az",
                "deployment",
                "group",
                "create",
                "--resource-group",
                resource_group,
                "--name",
                deployment_private,
                "--template-file",
                str(template),
                "--parameters",
                *inline_params_private,
            ],
            description="Deploy digest-pinned app with Easy Auth and without public ingress",
        ),
        CommandPlan(
            step="easy_auth_probe",
            argv=[
                "az",
                "containerapp",
                "auth",
                "show",
                "--resource-group",
                resource_group,
                "--name",
                app_name,
                "-o",
                "json",
            ],
            description="Verify Easy Auth enabled with Return401 before external ingress",
        ),
        CommandPlan(
            step="stage2_enable_external_ingress",
            argv=[
                "az",
                "deployment",
                "group",
                "create",
                "--resource-group",
                resource_group,
                "--name",
                deployment_ingress,
                "--template-file",
                str(template),
                "--parameters",
                *inline_params_public,
            ],
            description="Enable external HTTPS ingress only after Easy Auth verification",
        ),
    ]


def build_teardown_commands(*, resource_group: str, deployment_id: str) -> list[CommandPlan]:
    return [
        CommandPlan(
            step="inventory_verify",
            argv=[
                "az",
                "resource",
                "list",
                "-g",
                resource_group,
                "--query",
                "[].{name:name,type:type,tags:tags}",
                "-o",
                "json",
            ],
            description="List resources for ownership tag verification",
        ),
        CommandPlan(
            step="group_delete",
            argv=["az", "group", "delete", "--name", resource_group, "--yes", "--no-wait"],
            description="Delete authorised resource group",
        ),
        CommandPlan(
            step="delete_poll",
            argv=["az", "group", "exists", "--name", resource_group],
            description="Poll until resource group no longer exists",
        ),
    ]


def build_rollback_commands(*, resource_group: str, app_name: str, revision_name: str) -> list[CommandPlan]:
    return [
        CommandPlan(
            step="revision_show",
            argv=[
                "az",
                "containerapp",
                "revision",
                "show",
                "--resource-group",
                resource_group,
                "--name",
                app_name,
                "--revision",
                revision_name,
                "-o",
                "json",
            ],
            description="Verify target revision metadata and template",
        ),
        CommandPlan(
            step="revision_activate",
            argv=[
                "az",
                "containerapp",
                "revision",
                "activate",
                "--resource-group",
                resource_group,
                "--name",
                app_name,
                "--revision",
                revision_name,
            ],
            description="Activate governed revision",
        ),
    ]


def live_mutations_enabled() -> bool:
    auth = os.environ.get("NOVA_CLOUD_PROVISIONING_AUTHORISED") == "1"
    live = os.environ.get("NOVA_AZURE_LIVE_MUTATIONS") == "1"
    hard_stop = os.environ.get("NOVA_M27A_HARD_STOP", "1") == "1"
    return auth and live and not hard_stop


def _run_argv(argv: list[str], executor: Callable[[list[str]], subprocess.CompletedProcess[str]]) -> subprocess.CompletedProcess[str]:
    if not argv:
        return subprocess.CompletedProcess(argv, 2, "", "empty argv")
    if argv[0] == "docker":
        docker_bin = os.environ.get("NOVA_DOCKER_CLI", "docker")
        argv = [docker_bin, *argv[1:]]
        return subprocess.run(argv, capture_output=True, text=True, check=False)
    return executor(argv)


def build_partial_stage1_cleanup_commands(*, resource_group: str, deployment_name: str) -> list[CommandPlan]:
    """Remove a failed stage-2 or orphaned deployment without deleting the whole resource group."""
    return [
        CommandPlan(
            step="partial_deployment_list",
            argv=[
                "az",
                "deployment",
                "group",
                "list",
                "-g",
                resource_group,
                "--query",
                "[?contains(name, 'nova-stage')].name",
                "-o",
                "json",
            ],
            description="List staged deployments for selective cleanup",
        ),
        CommandPlan(
            step="partial_deployment_delete",
            argv=[
                "az",
                "deployment",
                "group",
                "delete",
                "--resource-group",
                resource_group,
                "--name",
                deployment_name,
                "--yes",
            ],
            description="Delete failed or superseded group deployment",
        ),
    ]


def build_post_deploy_validation_commands(*, resource_group: str, app_name: str) -> list[CommandPlan]:
    return [
        CommandPlan(
            step="containerapp_show",
            argv=[
                "az",
                "containerapp",
                "show",
                "--resource-group",
                resource_group,
                "--name",
                app_name,
                "-o",
                "json",
            ],
            description="Post-deploy configuration validation (read-only)",
        ),
        CommandPlan(
            step="easy_auth_probe",
            argv=[
                "az",
                "containerapp",
                "auth",
                "show",
                "--resource-group",
                resource_group,
                "--name",
                app_name,
                "-o",
                "json",
            ],
            description="Verify Easy Auth configuration present before ingress use",
        ),
    ]


def resolve_az_executor(az_path: str | None = None) -> tuple[str, Callable[[list[str]], subprocess.CompletedProcess[str]]]:
    wrapper = os.environ.get("NOVA_AZURE_CLI_WRAPPER")
    if wrapper:
        wrapper_path = Path(wrapper)

        def _run(argv: list[str]) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [str(wrapper_path), *argv],
                capture_output=True,
                text=True,
                check=False,
            )

        return wrapper, _run
    az = az_path or os.environ.get("AZ_PATH", "az")

    def _run(argv: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(argv, capture_output=True, text=True, check=False)

    return az, _run


def execute_plan(
    plans: list[CommandPlan],
    *,
    mode: str,
    guard_context: dict[str, Any],
) -> dict[str, Any]:
    guard = evaluate_deploy_guards(
        mode=mode,
        subscription_id=guard_context.get("subscription_id", ""),
        region=guard_context.get("region", "uksouth"),
        environment_name=guard_context.get("environment_name", "m27-demo"),
        deployment_id=guard_context.get("deployment_id", "DEPLOY-UNSET"),
        provisioning_authorised=os.environ.get("NOVA_CLOUD_PROVISIONING_AUTHORISED") == "1",
    )
    result: dict[str, Any] = {
        "mode": mode,
        "guard": guard,
        "live_mutations_enabled": live_mutations_enabled(),
        "steps": [],
        "executed_count": 0,
    }
    if guard.get("failures"):
        result["blocked"] = True
        result["failures"] = guard["failures"]
        return result

    started_at = os.environ.get("NOVA_DEPLOYMENT_STARTED_AT")
    expires_at = os.environ.get("NOVA_DEPLOYMENT_EXPIRES_AT")
    _, executor = resolve_az_executor()
    secrets = collect_sentinel_secrets()
    for plan in plans:
        entry: dict[str, Any] = {
            "step": plan.step,
            "description": plan.description,
            "argv_display": redact_argv(list(plan.argv), secrets),
        }
        if live_mutations_enabled():
            window_failures = live_deployment_window_failures(
                mode=mode,
                started_at_utc=started_at,
                expires_at_utc=expires_at,
            )
            if window_failures:
                result["blocked"] = True
                result["failures"] = window_failures
                entry["status"] = "blocked"
                entry["executed"] = False
                result["steps"].append(entry)
                break
        if not live_mutations_enabled():
            entry["status"] = "planned"
            entry["executed"] = False
            result["steps"].append(entry)
            continue
        proc = _run_argv(list(plan.argv), executor)
        step_rc = proc.returncode
        entry["executed"] = True
        entry["stdout_tail"] = redact_text((proc.stdout or "")[-500:], secrets)
        entry["stderr_tail"] = redact_text((proc.stderr or "")[-500:], secrets)
        entry["status"] = "ok" if step_rc == 0 else "failed"
        if plan.step == "acr_manifest_resolve" and step_rc == 0:
            tag = os.environ.get("NOVA_ACR_PUBLISH_TAG", "m27-hardened")
            repo = os.environ.get("NOVA_ACR_REPOSITORY", "nova-agent-workload")
            expected_amd64 = os.environ.get("NOVA_ACCEPTED_AMD64_MANIFEST_DIGEST")
            expected_config = os.environ.get("NOVA_ACCEPTED_IMAGE_CONFIG_DIGEST")
            registry_name = os.environ.get("NOVA_ACR_REGISTRY_NAME", "")
            if not registry_name:
                acr_host = os.environ.get("NOVA_ACR_LOGIN_SERVER", "")
                registry_name = acr_host.split(".")[0] if acr_host else ""
            metadata_stdout = ""
            if registry_name:
                metadata_argv = build_acr_manifest_show_metadata_argv(
                    registry_name=registry_name,
                    repository=repo,
                    tag=tag,
                )
                metadata_proc = _run_argv(metadata_argv, executor)
                entry["manifest_metadata_argv_display"] = redact_argv(metadata_argv, secrets)
                if metadata_proc.returncode == 0:
                    metadata_stdout = metadata_proc.stdout or ""
                else:
                    step_rc = 1
                    entry["status"] = "failed"
                    entry["returncode"] = step_rc
                    result["steps"].append(entry)
                    result["executed_count"] += 1
                    result["blocked"] = True
                    result["failures"] = ["MANIFEST_METADATA_SHOW_FAILED"]
                    break
            resolution = resolution_from_manifest_and_metadata(
                proc.stdout or "",
                metadata_stdout,
                repository=repo,
                tag=tag,
                expected_linux_amd64_manifest_digest=expected_amd64,
                expected_configuration_digest=expected_config,
            )
            if (
                resolution.linux_amd64_manifest_digest
                and resolution.oci_index_digest
                and not resolution.image_configuration_digest
                and registry_name
            ):
                platform_argv = build_acr_manifest_show_by_digest_argv(
                    registry_name=registry_name,
                    repository=repo,
                    manifest_digest=resolution.linux_amd64_manifest_digest,
                )
                platform_proc = _run_argv(platform_argv, executor)
                platform_meta_argv = build_acr_manifest_show_metadata_by_digest_argv(
                    registry_name=registry_name,
                    repository=repo,
                    manifest_digest=resolution.linux_amd64_manifest_digest,
                )
                platform_meta_proc = _run_argv(platform_meta_argv, executor)
                entry["platform_manifest_argv_display"] = redact_argv(platform_argv, secrets)
                entry["platform_metadata_argv_display"] = redact_argv(platform_meta_argv, secrets)
                if platform_proc.returncode == 0 and platform_meta_proc.returncode == 0:
                    resolution = resolution_from_manifest_and_metadata(
                        platform_proc.stdout or "",
                        platform_meta_proc.stdout or "",
                        repository=repo,
                        tag=tag,
                        expected_linux_amd64_manifest_digest=expected_amd64,
                        expected_configuration_digest=expected_config,
                    )
                    resolution = merge_platform_manifest_config(
                        AcrManifestResolution(
                            repository=repo,
                            tag=tag,
                            matches=resolution.matches or 1,
                            linux_amd64_manifest_digest=resolution.linux_amd64_manifest_digest,
                            image_configuration_digest=resolution.image_configuration_digest,
                            oci_index_digest=resolution.oci_index_digest,
                            ambiguous=resolution.ambiguous,
                            failure_reason=resolution.failure_reason,
                        ),
                        json.loads(platform_proc.stdout or "{}")
                        if platform_proc.stdout
                        else {},
                    )
                else:
                    resolution = AcrManifestResolution(
                        repository=resolution.repository,
                        tag=resolution.tag,
                        matches=resolution.matches,
                        linux_amd64_manifest_digest=resolution.linux_amd64_manifest_digest,
                        image_configuration_digest=None,
                        oci_index_digest=resolution.oci_index_digest,
                        ambiguous=resolution.ambiguous,
                        failure_reason="MANIFEST_PLATFORM_SHOW_FAILED",
                    )
            acceptance_failure = evaluate_acr_publication_acceptance(
                resolution,
                expected_linux_amd64_manifest_digest=expected_amd64,
                expected_configuration_digest=expected_config,
            )
            entry["manifest_resolution"] = asdict(resolution)
            if acceptance_failure:
                entry["status"] = "failed"
                entry["publication_acceptance_failure"] = acceptance_failure
                step_rc = 1
                result["publication_acceptance_failure"] = acceptance_failure
        if plan.step == "easy_auth_probe" and step_rc == 0:
            auth_failures = evaluate_easy_auth_probe(proc.stdout or "")
            if auth_failures:
                entry["status"] = "failed"
                entry["easy_auth_failures"] = auth_failures
                step_rc = 1
        entry["returncode"] = step_rc
        result["steps"].append(entry)
        result["executed_count"] += 1
        if step_rc != 0:
            result["blocked"] = True
            reason = (
                entry.get("publication_acceptance_failure")
                or (entry.get("easy_auth_failures") or [None])[0]
                or entry.get("manifest_resolution", {}).get("failure_reason")
            )
            result["failures"] = [reason or f"AZ_STEP_FAILED:{plan.step}"]
            break
    result["blocked"] = result.get("blocked", False)
    return result


def _stage2_secure_parameters(*, naming_prefix: str, enable_external_ingress: bool) -> dict[str, dict[str, Any]]:
    return {
        "namingPrefix": {"value": naming_prefix},
        "containerImage": {"value": os.environ.get("NOVA_CONTAINER_IMAGE_DIGEST", "")},
        "buildId": {"value": os.environ.get("NOVA_BUILD_ID", "m27-hardened")},
        "userAssignedIdentityResourceId": {"value": os.environ.get("NOVA_MANAGED_IDENTITY_ID", "")},
        "acrLoginServer": {"value": os.environ.get("NOVA_ACR_LOGIN_SERVER", "")},
        "managedEnvironmentId": {"value": os.environ.get("NOVA_CONTAINER_APPS_ENV_ID", "")},
        "entraTenantId": {"value": os.environ.get("NOVA_ENTRA_TENANT_ID", "")},
        "entraClientId": {"value": os.environ.get("NOVA_ENTRA_CLIENT_ID", "")},
        "entraClientSecret": {"value": os.environ.get("NOVA_ENTRA_CLIENT_SECRET", "")},
        "delegationSigningKey": {"value": os.environ.get("NOVA_A2A_DELEGATION_SIGNING_KEY", "")},
        "enableExternalIngress": {"value": enable_external_ingress},
    }


def execute_stage2_deployment(ctx: dict[str, str]) -> dict[str, Any]:
    rg = expected_resource_group(ctx["environment_name"], ctx["region"])
    naming_prefix = _naming_prefix(ctx["environment_name"])
    app_name = f"ca-{naming_prefix}-agent"
    template = REPO_ROOT / "infrastructure" / "bicep" / "stage2-application.bicep"
    deployment_private = f"nova-stage2-private-{ctx['deployment_id']}".lower()[:60]
    deployment_ingress = f"nova-stage2-ingress-{ctx['deployment_id']}".lower()[:60]
    params_tmp_dir: Path | None = None
    private_params_path: Path | None = None
    ingress_params_path: Path | None = None
    try:
        params_tmp_dir = Path(tempfile.mkdtemp(prefix="nova-stage2-"))
        private_params_path = params_tmp_dir / "parameters-private.json"
        ingress_params_path = params_tmp_dir / "parameters-ingress.json"
        private_params_path.write_text(
            json.dumps(_stage2_secure_parameters(naming_prefix=naming_prefix, enable_external_ingress=False)),
            encoding="utf-8",
        )
        ingress_params_path.write_text(
            json.dumps(_stage2_secure_parameters(naming_prefix=naming_prefix, enable_external_ingress=True)),
            encoding="utf-8",
        )
        private_params_path.chmod(0o600)
        ingress_params_path.chmod(0o600)
    except OSError as exc:
        return {
            "blocked": True,
            "failures": ["STAGE2_SECURE_PARAMETERS_FILE_FAILED"],
            "error": str(exc),
        }
    plans = [
        CommandPlan(
            step="stage2_create_private",
            argv=[
                "az",
                "deployment",
                "group",
                "create",
                "--resource-group",
                rg,
                "--name",
                deployment_private,
                "--template-file",
                str(template),
                "--parameters",
                f"@{private_params_path}",
            ],
            description="Deploy application with Easy Auth before public ingress",
        ),
        CommandPlan(
            step="easy_auth_probe",
            argv=[
                "az",
                "containerapp",
                "auth",
                "show",
                "--resource-group",
                rg,
                "--name",
                app_name,
                "-o",
                "json",
            ],
            description="Verify Easy Auth before enabling external ingress",
        ),
        CommandPlan(
            step="stage2_enable_external_ingress",
            argv=[
                "az",
                "deployment",
                "group",
                "create",
                "--resource-group",
                rg,
                "--name",
                deployment_ingress,
                "--template-file",
                str(template),
                "--parameters",
                f"@{ingress_params_path}",
            ],
            description="Enable external HTTPS ingress after authentication verification",
        ),
    ]
    guard_report = evaluate_deploy_guards(
        mode="deploy-app",
        subscription_id=ctx.get("subscription_id", ""),
        region=ctx.get("region", "uksouth"),
        environment_name=ctx.get("environment_name", "m27-demo"),
        deployment_id=ctx.get("deployment_id", "DEPLOY-UNSET"),
        provisioning_authorised=os.environ.get("NOVA_CLOUD_PROVISIONING_AUTHORISED") == "1",
    )
    if guard_report.get("failures"):
        return {"blocked": True, "guard": guard_report, "failures": guard_report["failures"]}
    try:
        return execute_plan(plans, mode="deploy-app", guard_context=ctx)
    finally:
        for path in (private_params_path, ingress_params_path):
            if path and path.is_file():
                path.unlink(missing_ok=True)
        if params_tmp_dir and params_tmp_dir.exists():
            try:
                params_tmp_dir.rmdir()
            except OSError:
                pass


def execute_teardown(
    *,
    resource_group: str,
    deployment_id: str,
    subscription_id: str,
    inventory: list[dict[str, Any]] | None,
    confirm: bool,
    dry_run: bool,
) -> dict[str, Any]:
    from azure_deployment.m26_teardown_guards import evaluate_teardown_guards

    guard = evaluate_teardown_guards(
        deployment_id=deployment_id,
        subscription_id=subscription_id,
        resource_group=resource_group,
        mock_inventory=inventory,
        confirm_destructive=confirm,
        dry_run=dry_run,
    )
    out: dict[str, Any] = {"guard": guard, "steps": [], "executed_count": 0}
    if guard.get("failures"):
        out["blocked"] = True
        return out
    if dry_run or not confirm:
        out["blocked"] = False
        out["dry_run"] = True
        out["plans"] = [p.__dict__ for p in build_teardown_commands(resource_group=resource_group, deployment_id=deployment_id)]
        return out
    if not live_mutations_enabled():
        out["plans"] = [p.__dict__ for p in build_teardown_commands(resource_group=resource_group, deployment_id=deployment_id)]
        out["blocked"] = False
        out["live_mutations_enabled"] = False
        return out

    _, executor = resolve_az_executor()
    deletion_verified = False
    poll_attempts = 0
    max_polls = int(os.environ.get("NOVA_TEARDOWN_POLL_ATTEMPTS", "36"))
    poll_interval = int(os.environ.get("NOVA_TEARDOWN_POLL_INTERVAL_SEC", "10"))
    for plan in build_teardown_commands(resource_group=resource_group, deployment_id=deployment_id):
        proc = _run_argv(plan.argv, executor)
        out["steps"].append({"step": plan.step, "returncode": proc.returncode, "executed": True})
        out["executed_count"] += 1
        if plan.step == "group_delete" and proc.returncode != 0:
            out["blocked"] = True
            out["failures"] = ["TEARDOWN_GROUP_DELETE_FAILED"]
            return out
        if plan.step == "delete_poll":
            for attempt in range(1, max_polls + 1):
                poll_attempts = attempt
                poll = executor(["az", "group", "exists", "--name", resource_group])
                exists = (poll.stdout or "").strip().lower() == "true"
                if not exists:
                    deletion_verified = True
                    break
                time.sleep(poll_interval)
            final_poll = executor(["az", "group", "exists", "--name", resource_group])
            deletion_verified = (final_poll.stdout or "").strip().lower() != "true"
    out["resource_group_exists_after_teardown"] = not deletion_verified
    out["teardown_deletion_verified"] = deletion_verified
    out["teardown_poll_attempts"] = poll_attempts
    if not deletion_verified:
        out["failures"] = out.get("failures", []) + ["TEARDOWN_DELETION_INCOMPLETE"]
        out["blocked"] = True
    return out


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="NOVA guarded Azure deploy operations")
    parser.add_argument("--mode", required=True)
    args = parser.parse_args()
    ctx = {
        "subscription_id": os.environ.get("NOVA_EXPECTED_SUBSCRIPTION_ID", ""),
        "region": os.environ.get("NOVA_DEPLOY_REGION", "uksouth"),
        "environment_name": os.environ.get("NOVA_DEPLOY_ENV", "m27-demo"),
        "deployment_id": os.environ.get("NOVA_DEPLOYMENT_ID", "DEPLOY-UNSET"),
    }
    rg = expected_resource_group(ctx["environment_name"], ctx["region"])
    plans: list[CommandPlan] = []
    if args.mode == "foundation":
        plans = build_stage1_foundation_commands(
            subscription_id=ctx["subscription_id"],
            region=ctx["region"],
            environment_name=ctx["environment_name"],
            deployment_id=ctx["deployment_id"],
        )
    elif args.mode == "deploy-app":
        image = os.environ.get("NOVA_CONTAINER_IMAGE_DIGEST", "")
        plans = build_stage2_application_commands(
            resource_group=rg,
            environment_name=ctx["environment_name"],
            container_image_digest_ref=image,
            build_id=os.environ.get("NOVA_BUILD_ID", "m27-hardened"),
            user_assigned_identity_id=os.environ.get("NOVA_MANAGED_IDENTITY_ID", ""),
            acr_login_server=os.environ.get("NOVA_ACR_LOGIN_SERVER", ""),
            managed_environment_id=os.environ.get("NOVA_CONTAINER_APPS_ENV_ID", ""),
            entra_tenant_id=os.environ.get("NOVA_ENTRA_TENANT_ID", ""),
            entra_client_id=os.environ.get("NOVA_ENTRA_CLIENT_ID", ""),
            deployment_id=ctx["deployment_id"],
        )
    elif args.mode == "publish-image":
        local_image = os.environ.get("NOVA_IMAGE_TAG", "nova-agent-workload:m26-hardened")
        publish_tag = local_image.split(":")[-1] if ":" in local_image else "m27-hardened"
        os.environ.setdefault("NOVA_ACR_PUBLISH_TAG", publish_tag)
        plans = build_publish_image_commands(
            acr_login_server=os.environ.get("NOVA_ACR_LOGIN_SERVER", "novam28m27demo.azurecr.io"),
            local_image=local_image,
            image_tag=publish_tag,
        )
        report = execute_plan(plans, mode="publish-image", guard_context=ctx)
        print(json.dumps(report, indent=2, sort_keys=True))
        raise SystemExit(0 if not report.get("blocked") else 3)
    elif args.mode == "execute-stage2":
        report = execute_stage2_deployment(ctx)
        print(json.dumps(report, indent=2, sort_keys=True))
        raise SystemExit(0 if not report.get("blocked") else 3)
    else:
        raise SystemExit(f"unsupported ops mode {args.mode}")
    report = execute_plan(plans, mode=args.mode, guard_context=ctx)
    print(json.dumps(report, indent=2, sort_keys=True))
    raise SystemExit(0 if not report.get("blocked") else 3)


if __name__ == "__main__":
    main()