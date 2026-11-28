"""CI/CD gap assessment for M21."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from platform_alm.paths import REPO_ROOT


def assess_ci_gap() -> dict[str, Any]:
    workflow = REPO_ROOT / ".github" / "workflows" / "ci.yml"
    text = workflow.read_text(encoding="utf-8") if workflow.is_file() else ""

    gaps_before = [
        "Single monolithic job re-ran milestone modules already covered by validate-repo.sh",
        "Duplicate A2A SDK installation",
        "Conflicting NOVA_A2A_DELEGATION_SIGNING_KEY values in one job",
        "No separate M19/M20/M21 delivery gate reporting",
        "No dependency caching",
        "No M20 strict gate in CI",
        "No release manifest or promotion policy validation",
    ]

    improvements_m21 = [
        "Split jobs: integrity, regression, delivery gates",
        "pip cache for MCP/A2A requirements",
        "Consolidated signing key injection",
        "M21 release-readiness module",
        "Independent gate results A–G",
    ]

    return {
        "milestone": "M21",
        "workflow_path": str(workflow.relative_to(REPO_ROOT)),
        "github_hosted_execution": "not_evidence_local_validation_only_unless_remote_run_occurs",
        "permissions_contents_read": "contents: read" in text,
        "gaps_identified_before_m21": gaps_before,
        "m21_improvements": improvements_m21,
        "pull_request_target_used": "pull_request_target" in text,
        "action_pinning_sha": "version_tags_used_documented_exception",
        "dependency_vulnerability_scan": "not_available_locally_recorded_limitation",
    }