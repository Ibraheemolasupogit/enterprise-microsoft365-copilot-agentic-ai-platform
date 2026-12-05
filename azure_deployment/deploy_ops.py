"""M27 Azure deployment operations — guarded command construction and execution."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from azure_deployment.deploy_guards import evaluate_deploy_guards, expected_resource_group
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
            step="acr_manifest_digest",
            argv=[
                "az",
                "acr",
                "repository",
                "show-manifests",
                "--name",
                acr_login_server.split(".")[0],
                "--repository",
                image_name,
                "--query",
                "[0].digest",
                "-o",
                "tsv",
            ],
            description="Retrieve digest-pinned manifest reference",
        ),
    ]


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
    """Stage 2 deploys Easy Auth and external ingress atomically (no unauthenticated public phase)."""
    root = bicep_root or REPO_ROOT / "infrastructure" / "bicep"
    template = root / "stage2-application.bicep"
    naming_prefix = _naming_prefix(environment_name)
    deployment_name = f"nova-stage2-{deployment_id}".lower()[:60]
    return [
        CommandPlan(
            step="stage2_create",
            argv=[
                "az",
                "deployment",
                "group",
                "create",
                "--resource-group",
                resource_group,
                "--name",
                deployment_name,
                "--template-file",
                str(template),
                "--parameters",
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
                "enableExternalIngress=true",
            ],
            description="Deploy Container App, Easy Auth, secrets, digest-pinned image",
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

    _, executor = resolve_az_executor()
    for plan in plans:
        entry: dict[str, Any] = {
            "step": plan.step,
            "description": plan.description,
            "argv_display": plan.argv,
        }
        if not live_mutations_enabled():
            entry["status"] = "planned"
            entry["executed"] = False
            result["steps"].append(entry)
            continue
        proc = _run_argv(plan.argv, executor)
        entry["executed"] = True
        entry["returncode"] = proc.returncode
        entry["stdout_tail"] = (proc.stdout or "")[-500:]
        entry["stderr_tail"] = (proc.stderr or "")[-500:]
        entry["status"] = "ok" if proc.returncode == 0 else "failed"
        result["steps"].append(entry)
        result["executed_count"] += 1
        if proc.returncode != 0:
            result["blocked"] = True
            result["failures"] = [f"AZ_STEP_FAILED:{plan.step}"]
            break
    result["blocked"] = result.get("blocked", False)
    return result


def execute_stage2_deployment(ctx: dict[str, str]) -> dict[str, Any]:
    rg = expected_resource_group(ctx["environment_name"], ctx["region"])
    naming_prefix = _naming_prefix(ctx["environment_name"])
    params = {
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
        "enableExternalIngress": {"value": True},
    }
    template = REPO_ROOT / "infrastructure" / "bicep" / "stage2-application.bicep"
    deployment_name = f"nova-stage2-{ctx['deployment_id']}".lower()[:60]
    plans = [
        CommandPlan(
            step="stage2_create",
            argv=[
                "az",
                "deployment",
                "group",
                "create",
                "--resource-group",
                rg,
                "--name",
                deployment_name,
                "--template-file",
                str(template),
                "--parameters",
                json.dumps(params),
            ],
            description="Deploy application with Easy Auth and secrets",
        )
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
    return execute_plan(plans, mode="deploy-app", guard_context=ctx)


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
    for plan in build_teardown_commands(resource_group=resource_group, deployment_id=deployment_id):
        proc = _run_argv(plan.argv, executor)
        out["steps"].append({"step": plan.step, "returncode": proc.returncode, "executed": True})
        out["executed_count"] += 1
        if plan.step == "delete_poll":
            for _ in range(30):
                poll = executor(["az", "group", "exists", "--name", resource_group])
                if poll.stdout.strip().lower() == "false":
                    break
                time.sleep(10)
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
        plans = build_publish_image_commands(
            acr_login_server=os.environ.get("NOVA_ACR_LOGIN_SERVER", "novam28m27demo.azurecr.io"),
            local_image=os.environ.get("NOVA_IMAGE_TAG", "nova-agent-workload:m26-hardened"),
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