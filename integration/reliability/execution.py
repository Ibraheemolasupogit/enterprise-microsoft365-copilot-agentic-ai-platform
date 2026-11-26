"""Bounded execution time for tool handlers — timeout does not imply mutation rollback."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
from typing import Callable, TypeVar

T = TypeVar("T")


def run_with_timeout(callable_fn: Callable[[], T], *, timeout_seconds: float) -> tuple[T | None, bool]:
    """Returns (result, timed_out). A timeout does not assert the underlying business mutation was cancelled."""
    if timeout_seconds <= 0:
        return callable_fn(), False
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(callable_fn)
        try:
            return future.result(timeout=timeout_seconds), False
        except FuturesTimeout:
            return None, True