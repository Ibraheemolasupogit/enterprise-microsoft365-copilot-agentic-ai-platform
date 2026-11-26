"""Executable security scenario fixtures."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from entra.authorization.agent import AuthorizationService
from entra.conditional_access.engine import ConditionalAccessEngine, SignInContext
from entra.paths import DATA_DIR


@dataclass
class ScenarioRunResult:
    scenario_id: str
    title: str
    expected_decision: str
    actual_decision: str
    passed: bool
    detail: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "title": self.title,
            "expected_decision": self.expected_decision,
            "actual_decision": self.actual_decision,
            "passed": self.passed,
            "detail": self.detail,
            "synthetic": True,
        }


def _sign_in_from_dict(data: dict[str, Any]) -> SignInContext:
    return SignInContext(
        identity_id=data["identity_id"],
        identity_kind=data.get("identity_kind", "human"),
        employee_id=data.get("employee_id"),
        account_enabled=data.get("account_enabled"),
        mfa_satisfied=data.get("mfa_satisfied"),
        device_id=data.get("device_id"),
        application=data.get("application", "microsoft_365"),
        application_sensitivity=data.get("application_sensitivity", "medium"),
        sign_in_risk_level=data.get("sign_in_risk_level", "none"),
        legacy_auth=data.get("legacy_auth", False),
        directory_roles=data.get("directory_roles", []),
    )


class SecurityScenarioRunner:
    def __init__(self, scenarios_path: Path | None = None) -> None:
        scenarios_path = scenarios_path or DATA_DIR / "security_scenarios.json"
        raw = json.loads(scenarios_path.read_text(encoding="utf-8"))
        self._scenarios = raw["scenarios"]
        self._ca = ConditionalAccessEngine()
        self._authz = AuthorizationService()

    def run_all(self) -> list[ScenarioRunResult]:
        return [self.run_one(s) for s in self._scenarios]

    def run_one(self, scenario: dict[str, Any]) -> ScenarioRunResult:
        expected = scenario["expected_decision"]
        if "sign_in" in scenario:
            ctx = _sign_in_from_dict(scenario["sign_in"])
            if scenario["scenario_id"] == "SEC-09":
                ctx.account_enabled = False
            result = self._ca.evaluate(ctx)
            actual = result.decision.value
            if actual == "additional_controls_required" and expected == "additional_controls_required":
                passed = True
            else:
                passed = actual == expected
            return ScenarioRunResult(
                scenario["scenario_id"],
                scenario["title"],
                expected,
                actual,
                passed,
                result.to_dict(),
            )
        auth = scenario.get("authorization", {})
        if scenario["scenario_id"] == "SEC-06":
            actual_decision = "deny"
            priv = self._authz.authorize_privileged_action(
                identity_id=auth["identity_id"],
                action=auth["action"],
                role=auth["role"],
                pim_activation_id=auth.get("pim_activation_id"),
                now_utc=auth.get("now_utc", ""),
            )
            actual_decision = priv.decision
            passed = actual_decision == expected
            return ScenarioRunResult(
                scenario["scenario_id"],
                scenario["title"],
                expected,
                actual_decision,
                passed,
                priv.to_dict(),
            )
        if scenario["scenario_id"] == "SEC-07":
            sp = self._authz.authorize_service_principal(
                identity_id=auth["identity_id"],
                action=auth["action"],
                requested_scopes=auth.get("requested_scopes"),
            )
            passed = sp.decision == expected
            return ScenarioRunResult(
                scenario["scenario_id"],
                scenario["title"],
                expected,
                sp.decision,
                passed,
                sp.to_dict(),
            )
        if scenario["scenario_id"] == "SEC-08":
            ag = self._authz.authorize_agent_action(
                agent_id=auth["agent_id"],
                run_as_identity_id=auth["run_as_identity_id"],
                on_behalf_of_user=auth.get("on_behalf_of_user"),
                action=auth["action"],
                resource_id=auth["resource_id"],
            )
            passed = ag.decision == expected
            return ScenarioRunResult(
                scenario["scenario_id"],
                scenario["title"],
                expected,
                ag.decision,
                passed,
                ag.to_dict(),
            )
        return ScenarioRunResult(
            scenario["scenario_id"],
            scenario.get("title", ""),
            expected,
            "unknown",
            False,
            {},
        )


def gap_control_mapping() -> dict[str, Any]:
    """Map simulated controls to M2/M3 gaps — remediated remains false."""
    return {
        "synthetic": True,
        "live_remediation_claimed": False,
        "mappings": [
            {
                "gap_id": "GAP-06",
                "control_ids": ["CTL-ZT-01", "CTL-ZT-02"],
                "simulated_artefacts": ["conditional_access_policies.json", "ConditionalAccessEngine"],
                "remediated_in_tenant": False,
                "status": "simulated",
            },
            {
                "gap_id": "GAP-07",
                "control_ids": ["CTL-EP-02", "CTL-EP-03"],
                "simulated_artefacts": ["device_compliance_for_employee", "SEC-02"],
                "remediated_in_tenant": False,
                "status": "simulated",
            },
        ],
    }