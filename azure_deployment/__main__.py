"""M25 Azure deployment readiness — preflight, assessment and gate (no cloud mutations)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from azure_deployment.architecture import build_target_architecture
from azure_deployment.cost import build_cost_assessment
from azure_deployment.gaps import build_production_gap_register
from azure_deployment.gate import evaluate_deployment_preflight_gate
from azure_deployment.paths import DOCS_AZURE, OUTPUT_DIR
from azure_deployment.preflight import run_preflight
from azure_deployment.security_model import build_security_model
from azure_deployment.teardown import build_teardown_plan
from azure_deployment.validation_plan import build_validation_plan


def _write_json(name: str, payload: dict[str, Any]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def _md(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def write_documentation(
    preflight: dict[str, Any],
    gaps: dict[str, Any],
    cost: dict[str, Any],
    architecture: dict[str, Any],
    security: dict[str, Any],
    validation: dict[str, Any],
    teardown: dict[str, Any],
) -> None:
    _md(
        DOCS_AZURE / "deployment-readiness-assessment.md",
        [
            "# Azure deployment readiness assessment (M25)",
            "",
            "**Status:** design-only · read-only preflight",
            "**Milestone:** M25",
            "",
            "## Programme boundary",
            "",
            "The original **24/24** local engineering programme (M24) remains the historical completion point. "
            "M25 adds Azure deployment **readiness and preflight** only — no resources are provisioned.",
            "",
            "## Executive summary",
            "",
            "- **Cloud provisioning authorised:** false",
            "- **Native production deployment authorised:** false",
            "- **Synthetic data only:** preserved",
            "- **MCP stdio:** remains an internal subprocess; no public MCP HTTP surface required",
            "",
            "## Runtime entry points reviewed",
            "",
            "| Surface | Bind | Production posture |",
            "| --- | --- | --- |",
            "| `extensions/custom_app/app.py` | 127.0.0.1 | Requires Entra and 0.0.0.0 bind adaptation |",
            "| `integration/rest/app.py` | 127.0.0.1 | Must not expose fixture auth publicly |",
            "| `integration/mcp` stdio | subprocess | Deploy unchanged inside container |",
            "| `multi_agent/a2a` specialists | 127.0.0.1 | In-container supervisor required |",
            "",
            "## Preflight snapshot",
            "",
            f"- Azure CLI available: **{preflight.get('azure_cli', {}).get('available')}**",
            f"- Authentication verified: **{preflight.get('authentication_verified')}**",
            f"- Offline assessment only: **{preflight.get('offline_architectural_assessment_only', False)}**",
            f"- Regional service availability verified: **{preflight.get('regional_service_availability_verified', False)}**",
            f"- Regional quota/capacity verified: **{preflight.get('regional_quota_and_capacity_verified', False)}**",
            "",
            "See [sanitised preflight evidence](sanitised-preflight-evidence.md) and machine-readable "
            "`azure_deployment/output/sanitised_preflight_evidence.json`.",
            "",
            "## Related artefacts",
            "",
            "- [Production gap register](production-gap-register.md)",
            "- [Target architecture](target-architecture.md)",
            "- [ADR-035](../architecture/decisions/ADR-035-azure-container-deployment-scope.md)",
        ],
    )

    blockers = preflight.get("blockers") or ["none recorded"]
    _md(
        DOCS_AZURE / "sanitised-preflight-evidence.md",
        [
            "# Sanitised Azure subscription preflight evidence",
            "",
            f"**Captured (UTC):** {preflight.get('captured_at_utc', 'generated_with_m25_module')}",
            "**Classification:** sanitised — subscription and tenant identifiers are hashed",
            "",
            "## Read-only policy (M25)",
            "",
            "No provider registration, role assignments, identity creation, subscription changes or resource creation.",
            "",
            "## CLI availability",
            "",
            f"- Available: **{preflight.get('azure_cli', {}).get('available')}**",
            f"- Version: **{preflight.get('azure_cli', {}).get('version') or 'not established'}**",
            "",
            "## Authentication and subscription",
            "",
            f"- Authentication verified: **{preflight.get('authentication_verified')}**",
            f"- Subscription access verified: **{preflight.get('subscription_access_verified')}**",
            f"- Active subscription (name only): **{(preflight.get('account') or {}).get('subscription_name')}**",
            f"- Tenant display name: **{(preflight.get('account') or {}).get('tenant_display_name', 'SANITISED')}**",
            f"- UK South service availability (live): **{preflight.get('regional_service_availability_verified')}**",
            f"- UK South quota API verified: **{(preflight.get('quotas') or {}).get('uksouth_quota_api_verified')}**",
            "",
            "### Container Apps (UK South)",
            "",
            f"- Queried: **{(preflight.get('container_apps_regional') or {}).get('queried')}**",
            f"- UK South available in provider metadata: **{(preflight.get('container_apps_regional') or {}).get('uksouth_container_apps_available')}**",
            "",
            "### Permissions and cost (read-only)",
            "",
            f"- Read/list permissions verified: **{(preflight.get('permissions') or {}).get('deployment_read_list_permissions_verified')}**",
            f"- Write permissions evidenced: **{(preflight.get('permissions') or {}).get('deployment_write_permissions_evidenced')}**",
            f"- Existing budgets queried: **{(preflight.get('cost_management') or {}).get('budget_query_performed')}**",
            "",
            "## Blockers",
            "",
            *[f"- {b}" for b in blockers],
        ],
    )

    gap_lines = [
        "# Production deployment gap register",
        "",
        "**Source:** repository inspection (M25)",
        "",
        f"- Deploy unchanged: **{gaps['summary']['deploy_unchanged_count']}**",
        f"- Adaptation required: **{gaps['summary']['adapt_required_count']}**",
        f"- Reference only: **{gaps['summary']['reference_only_count']}**",
        "",
        "| Component | Classification | Gap | Target milestone |",
        "| --- | --- | --- | --- |",
    ]
    for row in gaps["gaps"]:
        gap_lines.append(
            f"| {row['component']} | {row['classification']} | {row['gap']} | {row['remediation_milestone']} |"
        )
    _md(DOCS_AZURE / "production-gap-register.md", gap_lines)

    _md(
        DOCS_AZURE / "target-architecture.md",
        [
            "# Azure target architecture",
            "",
            f"**Decision:** {architecture['decision']}",
            "",
            "## Minimal viable deployment (M27 candidate)",
            "",
            *[f"- {c}" for c in architecture["minimal_viable"]["components"]],
            "",
            "## MCP boundary",
            "",
            architecture["mcp_stdio_boundary"],
            "",
            "## Comparison matrix",
            "",
            "| Dimension | Minimal | Reference |",
            "| --- | --- | --- |",
            *[
                f"| {row['dimension']} | {row['minimal']} | {row['reference']} |"
                for row in architecture["comparison_matrix"]
            ],
        ],
    )

    _md(
        DOCS_AZURE / "cost-finops-assessment.md",
        [
            "# Azure cost and FinOps assessment",
            "",
            f"**Budget target:** £{cost['budget_target_gbp']} (soft ceiling — not enforced in M25)",
            "",
            "Azure budget alerts are **not** hard spending caps. Teardown remains mandatory after validation.",
            "",
            "## Scenarios (indicative GBP)",
            "",
            "| Scenario | Low | High | Within £5 target (high bound) |",
            "| --- | --- | --- | --- |",
            *[
                f"| {key} | {val['total_estimate_gbp_low']} | {val['total_estimate_gbp_high']} | {val['within_budget_target_gbp']} |"
                for key, val in cost["scenarios"].items()
            ],
            "",
            "## Unknowns",
            "",
            *[f"- {u}" for u in cost["pricing_classification"]["unknowns"]],
            "",
            "## Subscription constraints (live preflight)",
            "",
            f"- Live data: **{cost['subscription_constraints'].get('live_preflight_available')}**",
            f"- Existing budgets queried: **{cost['subscription_constraints'].get('existing_budgets_queried')}**",
            "",
            "## Model interaction vs budget",
            "",
            f"- Deterministic agents on Azure within £5 (1h): **{cost['fits_budget_guidance'].get('deterministic_agents_on_azure_within_target')}**",
            f"- Model-backed inference authorised (M25): **{cost['fits_budget_guidance'].get('model_backed_inference_authorised_m25')}**",
            f"- Model-backed low-volume within £5 (1h): **{cost['fits_budget_guidance'].get('model_backed_low_volume_within_target')}**",
        ],
    )

    _md(
        DOCS_AZURE / "cloud-deployment-security-model.md",
        [
            "# Cloud deployment security model",
            "",
            "**M25:** design-only — live authentication and identities are not provisioned.",
            "",
            "## Controls required before M27",
            "",
            *[f"- {c}" for c in security["azure_controls_required_before_m27"]],
            "",
            "## Local simulations (not native Azure)",
            "",
            *[f"- {c}" for c in security["local_simulations_not_native_azure"]],
            "",
            "## Threats",
            "",
            "| ID | Threat | Impact |",
            "| --- | --- | --- |",
            *[
                f"| {t['id']} | {t['threat']} | {t['impact']} |"
                for t in security["threats"]
            ],
        ],
    )

    _md(
        DOCS_AZURE / "deployment-validation-rollback-plan.md",
        [
            "# Deployment validation and rollback plan (M27)",
            "",
            "**Executed in M25:** false",
            "**Partial live validation (S2, M28B):** tested — infrastructure, digest-pinned image, HTTPS, "
            "health/readiness and unauthenticated rejection evidenced; **V-04 / V-LIVE-02+** not satisfied "
            "(authentication defect). Detail: [`m28b-live-deployment-evidence.md`](m28b-live-deployment-evidence.md).",
            "",
            "## Required acceptance criteria",
            "",
            *[f"- {c['id']}: {c['criterion']}" for c in validation["required_criteria"]],
            "",
            "## M27 live experience (mandatory)",
            "",
            *[f"- {c['id']}: {c['criterion']}" for c in validation["m27_live_experience_criteria"]],
            "",
            "## M28 evidence (mandatory)",
            "",
            *[f"- {c['id']}: {c['criterion']}" for c in validation["m28_evidence_criteria"]],
            "",
            "## Model interaction",
            "",
            f"- Deterministic cloud execution feasible within budget: "
            f"**{validation['model_interaction_budget_assessment']['deterministic_cloud_execution']['feasible_within_gbp_5_one_hour']}**",
            f"- Model-backed classification: "
            f"**{validation['model_interaction_budget_assessment']['genuine_model_backed_interaction']['classification']}**",
            f"- Low-volume model feasibility: "
            f"**{validation['model_interaction_budget_assessment']['genuine_model_backed_interaction']['low_volume_feasibility_assessment']['feasibility_within_gbp_5_one_hour']}**",
            "",
            f"**Honesty rule:** {validation['model_interaction_budget_assessment']['honesty_rule']}",
            "",
            "## Rollback",
            "",
            f"- Strategy: {validation['rollback']['strategy']}",
            f"- Claimed executed: {validation['rollback']['not_claimed_executed']}",
        ],
    )

    _md(
        DOCS_AZURE / "teardown-verification-plan.md",
        [
            "# Teardown and residual resource verification plan",
            "",
            "**Execution authorised (M25):** false (assessment milestone)",
            "**Target:** M28",
            "**Executed (S2 session):** tested — see [M28B live deployment evidence](m28b-live-deployment-evidence.md) "
            "(teardown initiated 2026-12-19T01:32:55Z; resource group deletion verified 2026-12-19T01:54:08Z)",
            "",
            "## Principles",
            "",
            *[f"- {p}" for p in teardown["principles"]],
            "",
            "## Ordered cleanup",
            "",
            *[f"- {r}" for r in teardown["ordered_cleanup"]],
        ],
    )

    _md(
        DOCS_AZURE / "m25-m28-deployment-roadmap.md",
        [
            "# M25–M28 Azure deployment roadmap",
            "",
            "| Milestone | Scope | M25 status |",
            "| --- | --- | --- |",
            "| M25 | Production readiness and Azure preflight | **complete (assessment)** |",
            "| M26 | Cloud infrastructure and secure delivery | **complete (local implementation)** |",
            "| M27 | Live Azure deployment and operational validation | **tested** (S2 partial — auth defect open) |",
            "| M28 | FinOps, teardown and final cloud assurance | **tested** (M28A foundation + M28B S2 evidence) |",
            "| M29 | Cloud authentication remediation | planned |",
            "",
            "## M26 delivered scope",
            "",
            "- Dockerfile, container runtime and enterprise agent workspace",
            "- Bicep modules (compile-only until M27)",
            "- Manual Azure deployment workflow scaffold",
            "- Cloud authentication design with Easy Auth principal mapping",
            "- Teardown and smoke script guards",
            "",
            "## M27–M28 mandatory evidence",
            "",
            "Live HTTPS application, authenticated agent UI, real MCP and A2A execution, dashboards, "
            "Azure Monitor telemetry, genuine screenshots, sanitised logs, verified teardown and cost reconciliation.",
            "No fabricated screenshots or simulated cloud evidence.",
            "",
            "**M28B checkpoint (S2):** Verified HTTPS ingress, health/readiness, unauthenticated **401**, ACR manifest pin, "
            "and **verified teardown** are recorded in [`m28b-live-deployment-evidence.md`](m28b-live-deployment-evidence.md). "
            "**Authenticated** agent UI and several M27 live-experience criteria remain **open** pending M29. "
            "First foundation-only outcomes remain in [`m28a-first-foundation-session-evidence.md`](m28a-first-foundation-session-evidence.md).",
        ],
    )


def run_m26_assessment(*, skip_docker_build: bool = True) -> int:
    from azure_deployment.m26_gate import evaluate_m26_assurance_gate

    gate = evaluate_m26_assurance_gate(skip_docker_build=skip_docker_build)
    _write_json("m26_assurance_gate.json", gate)
    if not gate["m26_implementation_gate_passed"]:
        print("M26 assurance gate FAILED:", ", ".join(gate["failures"]), file=sys.stderr)
        return 1
    print("M26 local implementation gate passed (cloud deployment not authorised)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Azure deployment assessment (M25 preflight / M26 local gate)")
    parser.add_argument(
        "--skip-live-preflight",
        action="store_true",
        help="Use offline preflight stub (no az subprocess)",
    )
    parser.add_argument(
        "--m26",
        action="store_true",
        help="Run M26 local implementation assurance gate only",
    )
    parser.add_argument(
        "--m26-docker",
        action="store_true",
        help="Include Docker build smoke when running --m26",
    )
    args = parser.parse_args(argv)

    if args.m26:
        return run_m26_assessment(skip_docker_build=not args.m26_docker)

    preflight = (
        {
            "milestone": "M25",
            "synthetic": True,
            "read_only_preflight": True,
            "azure_cli": {"available": False, "error": "skipped_by_flag"},
            "authentication_verified": False,
            "subscription_access_verified": False,
            "regional_deployment_feasibility_established": False,
            "required_provider_status_established": False,
            "blockers": ["LIVE_PREFLIGHT_SKIPPED"],
            "offline_architectural_assessment_only": True,
        }
        if args.skip_live_preflight
        else run_preflight()
    )

    gaps = build_production_gap_register()
    cost = build_cost_assessment(preflight=preflight)
    architecture = build_target_architecture()
    security = build_security_model()
    validation = build_validation_plan()
    teardown = build_teardown_plan()

    write_documentation(preflight, gaps, cost, architecture, security, validation, teardown)

    _write_json("sanitised_preflight_evidence.json", preflight)
    _write_json("production_gap_register.json", gaps)
    _write_json("cost_finops_assessment.json", cost)
    _write_json("target_architecture_summary.json", architecture)
    _write_json("cloud_security_model.json", security)
    _write_json("deployment_validation_plan.json", validation)
    _write_json("teardown_verification_plan.json", teardown)

    gate = evaluate_deployment_preflight_gate(preflight=preflight)
    slim_gate = {k: v for k, v in gate.items() if k not in ("artefacts", "sanitised_preflight")}
    _write_json("deployment_preflight_gate.json", slim_gate)
    _write_json("deployment_preflight_gate_full.json", gate)

    if not gate["m25_deployment_preflight_gate_passed"]:
        print("M25 deployment preflight gate FAILED:", ", ".join(gate["failures"]), file=sys.stderr)
        return 1
    print("M25 deployment preflight assessment complete (cloud provisioning not authorised)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())