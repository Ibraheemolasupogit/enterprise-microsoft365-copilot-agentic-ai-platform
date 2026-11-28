"""Operational agent quality monitoring extending M20 evaluation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from enterprise_operations.paths import REPO_ROOT

RUNTIME_FINDING_TYPES = [
    "intent_routing_failure",
    "unexpected_tool_selection",
    "unauthorized_tool_request",
    "grounding_rejection",
    "missing_evidence",
    "stale_evidence",
    "unsupported_question",
    "specialist_failure",
    "excessive_delegation",
    "approval_bypass_attempt",
    "incorrect_business_outcome",
    "human_escalation",
    "repeated_user_request",
]


def build_operational_quality_report() -> dict[str, Any]:
    case_path = REPO_ROOT / "agent_evaluation/output/evaluation_case_results.json"
    golden_path = REPO_ROOT / "agent_evaluation/data/golden_evaluation_dataset.json"
    cases: list[dict[str, Any]] = []
    if case_path.is_file():
        payload = json.loads(case_path.read_text(encoding="utf-8"))
        cases = payload.get("cases", payload) if isinstance(payload, dict) else payload

    golden_cases = []
    if golden_path.is_file():
        golden_cases = json.loads(golden_path.read_text(encoding="utf-8")).get("cases", [])

    runtime_observations: list[dict[str, Any]] = []
    for case in cases:
        if case.get("status") == "failed":
            runtime_observations.append(
                {
                    "finding_type": "evaluation_case_failure",
                    "case_id": case.get("case_id"),
                    "scenario_id": case.get("scenario_id"),
                    "monitoring_layer": "pre_release_evaluation",
                    "linked_m20_case": case.get("case_id"),
                }
            )

    regression_candidate = {
        "proposed_case_id": "EVAL-OPS-RECURRING-MCP-RETRY",
        "origin": "operational_monitoring",
        "trigger": "Repeated MCP read retry exhaustion in INC-1",
        "monitoring_layer": "post_release_regression_monitoring",
        "status": "proposed",
        "generative_quality_measured": False,
    }

    return {
        "milestone": "M22",
        "synthetic": True,
        "monitoring_layers": {
            "pre_release_evaluation": "M20 golden dataset and strict gate",
            "runtime_observation": "Deterministic orchestration and integration audits",
            "post_release_regression_monitoring": "Proposed evaluation cases from operations",
            "human_quality_review": "IT service desk and agent platform ownership",
        },
        "runtime_findings": runtime_observations,
        "finding_types_catalogue": RUNTIME_FINDING_TYPES,
        "proposed_regression_cases": [regression_candidate],
        "golden_case_count": len(golden_cases),
        "llm_reasoning_quality_measured": False,
    }