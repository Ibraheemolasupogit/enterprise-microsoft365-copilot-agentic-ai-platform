"""Deterministic orchestration metrics counters."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class OrchestrationMetrics:
    task_completed: int = 0
    task_failed: int = 0
    delegation_success: int = 0
    delegation_denied: int = 0
    authorization_denied: int = 0
    duplicate_suppressed: int = 0
    human_escalation: int = 0
    specialist_timeout: int = 0
    read_retry: int = 0
    mcp_invocations: int = 0
    a2a_messages: int = 0
    max_depth_observed: int = 0

    def summary(self) -> dict[str, int]:
        total_tasks = self.task_completed + self.task_failed
        return {
            "task_completion_rate": (self.task_completed / total_tasks) if total_tasks else 0.0,
            "delegation_success_rate": (
                self.delegation_success / (self.delegation_success + self.delegation_denied)
                if (self.delegation_success + self.delegation_denied)
                else 0.0
            ),
            "specialist_failure_rate": (self.task_failed / total_tasks) if total_tasks else 0.0,
            "authorization_denial_rate": self.authorization_denied,
            "duplicate_suppression": self.duplicate_suppressed,
            "human_escalation_rate": self.human_escalation,
            "orchestration_depth_max": self.max_depth_observed,
            "mcp_tool_invocations": self.mcp_invocations,
            "a2a_messages": self.a2a_messages,
            "specialist_timeouts": self.specialist_timeout,
            "read_retries": self.read_retry,
        }


GLOBAL_METRICS = OrchestrationMetrics()