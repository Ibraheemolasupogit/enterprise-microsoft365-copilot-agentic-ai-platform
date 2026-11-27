"""M18 extension metrics — measured local execution separated from estimates."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExtensionMetrics:
    analytical_query_success: int = 0
    analytical_query_denied: int = 0
    analytical_abstention: int = 0
    model_policy_denials: int = 0
    structured_output_failures: int = 0
    grounding_incomplete: int = 0
    specialist_invocations: int = 0
    provider_failures: int = 0
    synthetic_input_tokens_estimated: int = 0
    synthetic_output_tokens_estimated: int = 0
    latencies_ms: list[float] = field(default_factory=list)

    def record_analytical_success(self, latency_ms: float) -> None:
        self.analytical_query_success += 1
        self.latencies_ms.append(latency_ms)

    def record_analytical_denied(self) -> None:
        self.analytical_query_denied += 1

    def record_abstention(self) -> None:
        self.analytical_abstention += 1

    def record_model_policy_denial(self, reason_codes: list[str]) -> None:
        self.model_policy_denials += 1
        _ = reason_codes

    def record_structured_output_failure(self) -> None:
        self.structured_output_failures += 1

    def record_grounding_incomplete(self) -> None:
        self.grounding_incomplete += 1

    def record_specialist_success(self, token_estimate: dict[str, int]) -> None:
        self.specialist_invocations += 1
        self.synthetic_input_tokens_estimated += int(token_estimate.get("input_tokens_estimated", 0))
        self.synthetic_output_tokens_estimated += int(token_estimate.get("output_tokens_estimated", 0))

    def record_provider_failure(self, failure_class: str) -> None:
        self.provider_failures += 1
        _ = failure_class

    def summary(self) -> dict[str, Any]:
        measured_latency = None
        if self.latencies_ms:
            measured_latency = round(sum(self.latencies_ms) / len(self.latencies_ms), 2)
        return {
            "analytical_query_success": self.analytical_query_success,
            "analytical_query_denied": self.analytical_query_denied,
            "analytical_abstention": self.analytical_abstention,
            "model_policy_denials": self.model_policy_denials,
            "structured_output_validation_failures": self.structured_output_failures,
            "grounding_incomplete": self.grounding_incomplete,
            "specialist_invocations": self.specialist_invocations,
            "provider_failures": self.provider_failures,
            "synthetic_input_tokens_estimated": self.synthetic_input_tokens_estimated,
            "synthetic_output_tokens_estimated": self.synthetic_output_tokens_estimated,
            "measured_local_latency_ms_avg": measured_latency,
        }


GLOBAL_EXTENSION_METRICS = ExtensionMetrics()


class LatencyTimer:
    def __enter__(self) -> "LatencyTimer":
        self._start = time.perf_counter()
        return self

    def __exit__(self, *args: object) -> None:
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000