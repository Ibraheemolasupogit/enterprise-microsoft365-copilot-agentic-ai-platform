"""Prevent premature live Copilot rollout while deployment gates remain failed."""

from __future__ import annotations

from copilot.contracts import RolloutDecision

M2_EXPECTED_BLOCKERS = 26
M2_EXPECTED_MATURITY = 1.15


class CopilotRolloutAuthorization:
    def authorise(
        self,
        *,
        m2_gate_passed: bool,
        blocker_count: int,
        maturity_score: float,
        human_change_approval: bool = False,
        live_licence_assignment_requested: bool = False,
    ) -> RolloutDecision:
        reasons: list[str] = []
        if not m2_gate_passed:
            reasons.append("M2_COPILOT_GATE_FAILED")
        if blocker_count != M2_EXPECTED_BLOCKERS:
            reasons.append("M2_BLOCKER_COUNT_MISMATCH")
        if maturity_score != M2_EXPECTED_MATURITY:
            reasons.append("M2_MATURITY_BASELINE_ALTERED")
        if live_licence_assignment_requested:
            reasons.append("LIVE_LICENCE_ASSIGNMENT_NOT_AUTHORISED")
        if not human_change_approval:
            reasons.append("HUMAN_CHANGE_APPROVAL_REQUIRED")

        permitted = len(reasons) == 0
        decision = "permit" if permitted else "deny"
        return RolloutDecision(decision=decision, live_rollout_permitted=permitted, reason_codes=reasons)