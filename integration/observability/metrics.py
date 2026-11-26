"""Lightweight in-process invocation metrics."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any


@dataclass
class InvocationMetrics:
    counts: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    latencies_ms: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))

    def record(self, tool_name: str, outcome: str, latency_ms: float | None) -> None:
        self.counts[f"{tool_name}:{outcome}"] += 1
        if latency_ms is not None:
            self.latencies_ms[tool_name].append(latency_ms)

    def summary(self) -> dict[str, Any]:
        return {
            "counts": dict(self.counts),
            "average_latency_ms": {
                tool: (sum(vals) / len(vals) if vals else None)
                for tool, vals in self.latencies_ms.items()
            },
        }


GLOBAL_METRICS = InvocationMetrics()