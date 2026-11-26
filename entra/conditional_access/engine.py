"""Local Conditional Access policy simulator — not Microsoft Entra enforcement."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from entra.identity.model import IdentityCatalogue, device_compliance_for_employee, load_identity_catalogue
from entra.paths import CANONICAL_DATASET, DATA_DIR

DISCLAIMER = (
    "NOVA local CA simulator — results are deterministic design artefacts, "
    "not evidence of Entra Conditional Access enforcement."
)


class CADecision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    ADDITIONAL_CONTROLS_REQUIRED = "additional_controls_required"
    NOT_APPLICABLE = "not_applicable"


@dataclass
class SignInContext:
    identity_id: str
    identity_kind: str = "human"
    employee_id: str | None = None
    account_enabled: bool | None = None
    mfa_satisfied: bool | None = None
    device_id: str | None = None
    device_compliance: str | None = None
    application: str = "microsoft_365"
    application_sensitivity: str = "medium"
    sign_in_risk_level: str = "none"
    user_risk_level: str = "none"
    legacy_auth: bool = False
    directory_roles: list[str] = field(default_factory=list)
    report_only_override: bool | None = None


@dataclass
class PolicyEvaluationResult:
    decision: CADecision
    reason_codes: list[str]
    matched_policies: list[str]
    report_only_hits: list[str]
    missing_context: list[str]
    fail_closed: bool
    synthetic: bool = True
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision.value,
            "reason_codes": self.reason_codes,
            "matched_policies": self.matched_policies,
            "report_only_hits": self.report_only_hits,
            "missing_context": self.missing_context,
            "fail_closed": self.fail_closed,
            "synthetic": self.synthetic,
            "disclaimer": self.disclaimer,
        }


def _condition_matches(policy: dict[str, Any], ctx: SignInContext) -> bool:
    cond = policy.get("conditions", {})
    if "identity_ids" in cond and ctx.identity_id not in cond["identity_ids"]:
        return False
    if "identity_kinds" in cond and ctx.identity_kind not in cond["identity_kinds"]:
        return False
    if "account_enabled" in cond and ctx.account_enabled is not None:
        if bool(cond["account_enabled"]) != bool(ctx.account_enabled):
            return False
    if "legacy_auth" in cond and bool(cond["legacy_auth"]) != bool(ctx.legacy_auth):
        return False
    if "sign_in_risk_levels" in cond and ctx.sign_in_risk_level not in cond["sign_in_risk_levels"]:
        return False
    if "application_sensitivity" in cond and ctx.application_sensitivity not in cond["application_sensitivity"]:
        return False
    apps = cond.get("applications", ["all"])
    if "all" not in apps and ctx.application not in apps:
        return False
    if "directory_roles" in cond:
        if not any(r in ctx.directory_roles for r in cond["directory_roles"]):
            return False
    if "device_compliance_states" in cond:
        state = ctx.device_compliance or "unknown"
        if state not in cond["device_compliance_states"]:
            return False
    return True


def _grant_effect(grant: dict[str, Any], ctx: SignInContext, missing: list[str]) -> tuple[CADecision, list[str]]:
    effect = grant.get("effect", "deny")
    reasons = [grant.get("reason_code", effect)]
    if effect == "deny":
        return CADecision.DENY, reasons
    if effect == "allow":
        return CADecision.ALLOW, reasons
    if effect == "additional_controls_required":
        if grant.get("required_mfa") and not ctx.mfa_satisfied:
            return CADecision.ADDITIONAL_CONTROLS_REQUIRED, reasons
        if grant.get("required_device_compliance"):
            if ctx.device_compliance is None:
                missing.append("device_compliance")
                return CADecision.DENY, reasons + ["MISSING_DEVICE_CONTEXT_FAIL_CLOSED"]
            if ctx.device_compliance != "compliant":
                return CADecision.ADDITIONAL_CONTROLS_REQUIRED, reasons
        return CADecision.ALLOW, reasons + ["CONTROLS_SATISFIED"]
    return CADecision.DENY, reasons


class ConditionalAccessEngine:
    def __init__(
        self,
        policies: list[dict[str, Any]] | None = None,
        catalogue: IdentityCatalogue | None = None,
        dataset: dict[str, Any] | None = None,
    ) -> None:
        if policies is None:
            raw = json.loads((DATA_DIR / "conditional_access_policies.json").read_text(encoding="utf-8"))
            policies = raw["policies"]
        self._policies = sorted(policies, key=lambda p: int(p.get("priority", 999)))
        self._catalogue = catalogue or load_identity_catalogue()
        if dataset is None:
            dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._dataset = dataset

    def enrich_context(self, ctx: SignInContext) -> SignInContext:
        record = self._catalogue.get(ctx.identity_id)
        if record:
            if ctx.account_enabled is None:
                ctx.account_enabled = record.account_enabled
            if ctx.mfa_satisfied is None:
                ctx.mfa_satisfied = record.mfa_registered
            if not ctx.directory_roles:
                ctx.directory_roles = list(record.directory_roles)
            if ctx.employee_id is None:
                ctx.employee_id = record.employee_id
            if not ctx.identity_kind or ctx.identity_kind == "human":
                ctx.identity_kind = record.kind
        if ctx.device_compliance is None and ctx.employee_id:
            ctx.device_compliance = device_compliance_for_employee(
                self._dataset, ctx.employee_id, ctx.device_id
            )
        return ctx

    def evaluate(self, ctx: SignInContext) -> PolicyEvaluationResult:
        ctx = self.enrich_context(ctx)
        missing: list[str] = []
        if ctx.account_enabled is None:
            missing.append("account_enabled")
        if ctx.mfa_satisfied is None:
            missing.append("mfa_satisfied")
        if missing:
            return PolicyEvaluationResult(
                decision=CADecision.DENY,
                reason_codes=["MISSING_CONTEXT_FAIL_CLOSED"],
                matched_policies=[],
                report_only_hits=[],
                missing_context=missing,
                fail_closed=True,
            )

        matched: list[str] = []
        report_only: list[str] = []
        deny_codes: list[str] = []
        additional_codes: list[str] = []
        allow_codes: list[str] = []

        for policy in self._policies:
            if policy.get("state") != "enabled":
                continue
            if not _condition_matches(policy, ctx):
                continue
            pid = policy["policy_id"]
            if policy.get("report_only"):
                report_only.append(pid)
                continue
            matched.append(pid)
            grant = policy.get("grant", {})
            effect, codes = _grant_effect(grant, ctx, missing)
            if effect == CADecision.DENY:
                deny_codes.extend(codes)
            elif effect == CADecision.ADDITIONAL_CONTROLS_REQUIRED:
                additional_codes.extend(codes)
            elif effect == CADecision.ALLOW:
                allow_codes.extend(codes)

        if deny_codes:
            return PolicyEvaluationResult(
                decision=CADecision.DENY,
                reason_codes=deny_codes,
                matched_policies=matched,
                report_only_hits=report_only,
                missing_context=missing,
                fail_closed=True,
            )
        if additional_codes:
            return PolicyEvaluationResult(
                decision=CADecision.ADDITIONAL_CONTROLS_REQUIRED,
                reason_codes=additional_codes,
                matched_policies=matched,
                report_only_hits=report_only,
                missing_context=missing,
                fail_closed=False,
            )
        if allow_codes:
            return PolicyEvaluationResult(
                decision=CADecision.ALLOW,
                reason_codes=allow_codes,
                matched_policies=matched,
                report_only_hits=report_only,
                missing_context=missing,
                fail_closed=False,
            )
        return PolicyEvaluationResult(
            decision=CADecision.DENY,
            reason_codes=["IMPLICIT_DENY_FAIL_CLOSED"],
            matched_policies=matched,
            report_only_hits=report_only,
            missing_context=missing,
            fail_closed=True,
        )