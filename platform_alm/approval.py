"""Human release approval binding — reuses M13/M19 patterns without a new engine."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from platform_alm.paths import DATA_DIR


def _fingerprint(artefacts: dict[str, Any]) -> str:
    canonical = json.dumps(artefacts, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_approval_matrix() -> dict[str, Any]:
    return json.loads((DATA_DIR / "release_approval_matrix.json").read_text(encoding="utf-8"))


def evaluate_approval(
    *,
    release_id: str,
    artefacts: dict[str, Any],
    approvals: list[dict[str, Any]],
    target_environment: str,
    change_class: str = "standard_release",
) -> dict[str, Any]:
    matrix = load_approval_matrix()
    policy = matrix["change_classes"].get(change_class, {})
    required_roles = set(policy.get("required_approver_roles", []))
    forbidden_self = policy.get("forbid_self_approval", True)

    fingerprint = _fingerprint(artefacts)
    now = datetime.now(timezone.utc)
    reasons: list[str] = []

    if not approvals:
        reasons.append("MISSING_APPROVAL")
        return {"approved": False, "reasons": reasons, "artefact_fingerprint": fingerprint}

    seen_roles: set[str] = set()
    for approval in approvals:
        if approval.get("release_id") != release_id:
            reasons.append("APPROVAL_WRONG_RELEASE")
        if approval.get("artefact_fingerprint") != fingerprint:
            reasons.append("APPROVAL_ARTEFACT_MISMATCH")
        if approval.get("target_environment") != target_environment:
            reasons.append("UNAUTHORIZED_TARGET_ENVIRONMENT")
        expires = approval.get("expires_at")
        if expires:
            expiry = datetime.fromisoformat(expires.replace("Z", "+00:00"))
            if expiry < now:
                reasons.append("APPROVAL_EXPIRED")
        role = approval.get("approver_role", "")
        if approval.get("revoked") is True:
            reasons.append("APPROVAL_REVOKED")
        if role not in matrix["allowed_approver_roles"]:
            reasons.append("UNAUTHORIZED_APPROVER")
        if forbidden_self and approval.get("author_id") == approval.get("approver_id"):
            reasons.append("SELF_APPROVAL_PROHIBITED")
        if role in {"automated_agent", "operations_concierge_agent"} and target_environment == "production":
            reasons.append("AGENT_CANNOT_APPROVE_PRODUCTION")
        seen_roles.add(role)

    if not required_roles.issubset(seen_roles):
        reasons.append("MISSING_REQUIRED_APPROVER_ROLE")

    return {
        "approved": not reasons,
        "reasons": sorted(set(reasons)),
        "artefact_fingerprint": fingerprint,
        "required_roles": sorted(required_roles),
        "observed_roles": sorted(seen_roles),
    }