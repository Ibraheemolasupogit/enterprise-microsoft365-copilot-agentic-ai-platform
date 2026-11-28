"""Deterministic fault injection for local reliability evaluation."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Iterator

from copilot.operations_concierge.state import RUNTIME_STATE


@dataclass
class FaultSequence:
    name: str
    transient_read_failures_before_success: int = 0
    force_permanent_read_failure: bool = False
    mutation_delay_seconds: float = 0.0
    force_mutation_failure: bool = False
    notes: str = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "transient_read_failures_before_success": self.transient_read_failures_before_success,
            "force_permanent_read_failure": self.force_permanent_read_failure,
            "mutation_delay_seconds": self.mutation_delay_seconds,
            "force_mutation_failure": self.force_mutation_failure,
            "notes": self.notes,
        }


FAULT_MATRIX: list[FaultSequence] = [
    FaultSequence("transient_read_then_success", transient_read_failures_before_success=1),
    FaultSequence("read_retry_exhaustion", transient_read_failures_before_success=10),
    FaultSequence("permanent_read_failure", force_permanent_read_failure=True),
    FaultSequence("mutation_timeout_surface", mutation_delay_seconds=2.0),
    FaultSequence("mutation_controlled_failure", force_mutation_failure=True),
]


@contextmanager
def apply_fault(sequence: FaultSequence) -> Iterator[None]:
    RUNTIME_STATE.reset()
    prev = (
        RUNTIME_STATE.transient_read_failures_before_success,
        RUNTIME_STATE.force_permanent_read_failure,
        RUNTIME_STATE.mutation_delay_seconds,
        RUNTIME_STATE.force_mutation_failure,
    )
    RUNTIME_STATE.transient_read_failures_before_success = sequence.transient_read_failures_before_success
    RUNTIME_STATE.force_permanent_read_failure = sequence.force_permanent_read_failure
    RUNTIME_STATE.mutation_delay_seconds = sequence.mutation_delay_seconds
    RUNTIME_STATE.force_mutation_failure = sequence.force_mutation_failure
    try:
        yield
    finally:
        RUNTIME_STATE.transient_read_failures_before_success = prev[0]
        RUNTIME_STATE.force_permanent_read_failure = prev[1]
        RUNTIME_STATE.mutation_delay_seconds = prev[2]
        RUNTIME_STATE.force_mutation_failure = prev[3]