"""M27/M28 deployment validation and rollback acceptance criteria (not executed in M25)."""

from __future__ import annotations

from typing import Any


def build_validation_plan() -> dict[str, Any]:
    required = [
        {"id": "V-01", "criterion": "Infrastructure provisioned in dedicated resource group", "required": True},
        {"id": "V-02", "criterion": "Container image built and pushed to ACR with recorded digest", "required": True},
        {"id": "V-03", "criterion": "Container App revision healthy and reachable via HTTPS", "required": True},
        {"id": "V-04", "criterion": "Authenticated application access succeeds with Entra test user", "required": True},
        {"id": "V-05", "criterion": "Unauthenticated or invalid token requests rejected", "required": True},
        {"id": "V-06", "criterion": "Governed agent workflow with human approval enforced", "required": True},
        {"id": "V-07", "criterion": "MCP stdio and A2A interaction within single container boundary", "required": True},
        {"id": "V-08", "criterion": "Idempotent business operation demonstrated", "required": True},
        {"id": "V-09", "criterion": "Application telemetry emitted to Azure Monitor / Log Analytics", "required": True},
        {"id": "V-10", "criterion": "Controlled failure handling visible in health/ready endpoints", "required": True},
        {"id": "V-11", "criterion": "Revision rollback validated where Container Apps supports it", "required": True},
        {"id": "V-12", "criterion": "Sanitised deployment evidence captured before teardown", "required": True},
    ]

    m27_live_experience = [
        {
            "id": "V-LIVE-01",
            "criterion": "Actual Azure-hosted HTTPS application (not localhost port-forward only)",
            "required": True,
        },
        {
            "id": "V-LIVE-02",
            "criterion": "Authenticated interactive agent interface rendered from cloud endpoint",
            "required": True,
        },
        {
            "id": "V-LIVE-03",
            "criterion": "Genuine user–agent interactions recorded with correlation identifiers",
            "required": True,
        },
        {"id": "V-LIVE-04", "criterion": "Actual MCP tool execution against in-container stdio server", "required": True},
        {"id": "V-LIVE-05", "criterion": "Actual A2A specialist delegation within container boundary", "required": True},
        {
            "id": "V-LIVE-06",
            "criterion": "Human approval and governed business workflow enforced on mutation",
            "required": True,
        },
        {"id": "V-LIVE-07", "criterion": "Operational and executive dashboards served from deployed revision", "required": True},
    ]

    m28_evidence = [
        {
            "id": "V-EV-01",
            "criterion": "Azure Monitor telemetry queries return sanitised results from live deployment",
            "required": True,
        },
        {"id": "V-EV-02", "criterion": "Failure handling and rollback evidence (revision change or health degradation drill)", "required": True},
        {
            "id": "V-EV-03",
            "criterion": "Genuine screenshots captured from deployed HTTPS URL (no fabricated UI)",
            "required": True,
        },
        {
            "id": "V-EV-04",
            "criterion": "Sanitised deployment logs and execution results stored in repository evidence paths",
            "required": True,
        },
        {"id": "V-EV-05", "criterion": "Verified infrastructure teardown with deletion confirmation", "required": True},
        {
            "id": "V-EV-06",
            "criterion": "Actual cost reconciliation when billing data becomes available",
            "required": True,
        },
    ]

    model_interaction = {
        "deterministic_cloud_execution": {
            "description": "Run existing fixture/synthetic agent orchestration in Azure without calling a paid LLM",
            "feasible_within_gbp_5_one_hour": True,
            "evidence_class": "live_infrastructure_deterministic_agents",
        },
        "genuine_model_backed_interaction": {
            "description": "At least one inference call to Azure OpenAI, Foundry or equivalent metered model API",
            "authorised_m25": False,
            "optional_m27_enhancement": True,
            "classification": "optional_not_currently_authorised",
            "low_volume_feasibility_assessment": {
                "pricing_basis": "documented_pay_per_token_models_if_authorised",
                "official_references": [
                    "https://azure.microsoft.com/en-gb/pricing/details/cognitive-services/openai-service/",
                    "https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/manage-costs",
                ],
                "conclusion": (
                    "Low-token inference may fit within the NOVA incremental envelope alongside "
                    "minimal Container Apps runtime, but metered cost is unknown until model SKU, "
                    "region availability and quota are confirmed at authorisation time. "
                    "Metered inference is not required to pass M27 deterministic demonstrations."
                ),
                "feasibility_within_gbp_5_one_hour": "indeterminate_until_authorised",
                "does_not_automatically_exceed_budget": True,
            },
            "evidence_class": "requires_explicit_authorisation_and_measured_inference",
        },
        "honesty_rule": "Do not claim model-backed interaction unless measured inference charges or API logs exist",
    }

    optional = [
        {"id": "V-OPT-01", "criterion": "Private ingress with VNET integration", "required": False},
        {"id": "V-OPT-02", "criterion": "Azure Front Door or WAF", "required": False},
        {"id": "V-OPT-03", "criterion": "Multi-replica horizontal scale test", "required": False},
        {"id": "V-OPT-04", "criterion": "Single genuine model-backed agent turn (only if separately authorised)", "required": False},
    ]

    return {
        "milestone": "M25",
        "target_validation_milestone": "M27",
        "target_assurance_milestone": "M28",
        "tests_executed_m25": False,
        "tests_executed_m27": False,
        "tests_executed_m28": False,
        "fabricated_screenshots_permitted": False,
        "simulated_cloud_evidence_permitted": False,
        "required_criteria": required,
        "m27_live_experience_criteria": m27_live_experience,
        "m28_evidence_criteria": m28_evidence,
        "model_interaction_budget_assessment": model_interaction,
        "optional_enhancements": optional,
        "rollback": {
            "strategy": "activate_previous_container_app_revision",
            "prerequisites": ["prior_revision_healthy", "image_digest_pinned_in_manifest"],
            "not_claimed_executed": True,
        },
    }