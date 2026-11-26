"""Compliance, configuration and endpoint security policy evaluation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from intune.contracts import ComplianceAssessmentResult, ComplianceState, PolicyEvaluationFinding, PolicyKind
from intune.inventory.catalogue import DeviceInventoryCatalogue
from intune.paths import DATA_DIR


class CompliancePolicyEngine:
    DISCLAIMER = (
        "NOVA local Intune compliance simulator — not evidence of Microsoft Intune enforcement."
    )

    def __init__(
        self,
        catalogue: DeviceInventoryCatalogue | None = None,
        data_dir: Path | None = None,
    ) -> None:
        self._catalogue = catalogue or DeviceInventoryCatalogue()
        data_dir = data_dir or DATA_DIR
        self._compliance = json.loads((data_dir / "compliance_policies.json").read_text(encoding="utf-8"))
        self._profiles = json.loads((data_dir / "configuration_profiles.json").read_text(encoding="utf-8"))
        self._baselines = json.loads((data_dir / "endpoint_security_baselines.json").read_text(encoding="utf-8"))

    def _evaluate_rule(self, device: Any, rule: dict[str, Any]) -> PolicyEvaluationFinding | None:
        rule_type = rule["type"]
        policy_id = rule["policy_id"]
        kind: PolicyKind = rule.get("policy_kind", "compliance_policy")  # type: ignore[assignment]

        if rule_type == "encryption_required":
            if not device.encryption_enabled:
                return PolicyEvaluationFinding(policy_id, kind, "non_compliant", "ENCRYPTION_REQUIRED")
        elif rule_type == "minimum_os_version":
            minimum = rule.get("minimum_version", "")
            if device.os_version < minimum:
                return PolicyEvaluationFinding(policy_id, kind, "non_compliant", "OS_VERSION_BELOW_MINIMUM")
        elif rule_type == "endpoint_protection":
            if not device.endpoint_protection_active:
                return PolicyEvaluationFinding(policy_id, kind, "non_compliant", "ENDPOINT_PROTECTION_INACTIVE")
        elif rule_type == "password_policy":
            if not device.password_policy_compliant:
                return PolicyEvaluationFinding(policy_id, kind, "non_compliant", "PASSWORD_POLICY_NON_COMPLIANT")
        elif rule_type == "security_updates":
            if not device.security_updates_compliant:
                return PolicyEvaluationFinding(policy_id, kind, "non_compliant", "SECURITY_UPDATES_MISSING")
        elif rule_type == "managed_device":
            if device.managed_device_required and device.management_state != "managed":
                return PolicyEvaluationFinding(policy_id, kind, "non_compliant", "DEVICE_NOT_MANAGED")
        elif rule_type == "device_risk":
            if device.device_risk_level in rule.get("blocked_levels", ["high"]):
                return PolicyEvaluationFinding(policy_id, kind, "non_compliant", "DEVICE_RISK_ELEVATED")
        elif rule_type == "compliance_evidence_fresh":
            if self._catalogue.compliance_evidence_stale(device.device_id):
                return PolicyEvaluationFinding(policy_id, kind, "unknown", "COMPLIANCE_EVIDENCE_STALE")
        return None

    def assess(self, device_id: str) -> ComplianceAssessmentResult:
        device = self._catalogue.get_device(device_id)
        findings: list[PolicyEvaluationFinding] = []
        reason_codes: list[str] = []

        for catalogue in (self._compliance["policies"], self._profiles["profiles"], self._baselines["baselines"]):
            for policy in catalogue:
                for rule in policy.get("rules", []):
                    rule = {**rule, "policy_id": policy["policy_id"], "policy_kind": policy.get("policy_kind")}
                    finding = self._evaluate_rule(device, rule)
                    if finding:
                        findings.append(finding)
                        reason_codes.append(finding.reason_code)

        if not device.compliance_evidence_at:
            pid = self._compliance["policies"][0]["policy_id"]
            findings.append(
                PolicyEvaluationFinding(pid, "compliance_policy", "unknown", "MISSING_COMPLIANCE_EVIDENCE")
            )
            reason_codes.append("MISSING_COMPLIANCE_EVIDENCE")

        if any(f.state == "non_compliant" for f in findings):
            overall: ComplianceState = "non_compliant"
            fail_closed = True
        elif any(f.state == "unknown" for f in findings):
            overall = "unknown"
            fail_closed = True
        else:
            overall = "compliant"
            fail_closed = False

        return ComplianceAssessmentResult(
            device_id=device_id,
            overall_state=overall,
            reason_codes=sorted(set(reason_codes)),
            findings=findings,
            fail_closed=fail_closed,
        )

    def detect_policy_conflicts(self) -> list[dict[str, Any]]:
        """Surface overlapping assignments for test coverage."""
        conflicts = []
        seen_os: dict[str, str] = {}
        for policy in self._compliance["policies"]:
            for rule in policy.get("rules", []):
                if rule.get("type") == "minimum_os_version":
                    key = rule.get("platform", "all")
                    prior = seen_os.get(key)
                    if prior and prior != rule.get("minimum_version"):
                        conflicts.append(
                            {
                                "conflict_type": "minimum_os_version_mismatch",
                                "platform": key,
                                "policy_ids": [prior, policy["policy_id"]],
                                "synthetic": True,
                            }
                        )
                    seen_os[key] = policy["policy_id"]
        return conflicts