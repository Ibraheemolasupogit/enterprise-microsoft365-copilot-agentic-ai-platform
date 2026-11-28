"""Bounded local latency measurements — not production SLA claims."""

from __future__ import annotations

import statistics
import time
from typing import Any

from copilot.knowledge_agent.retrieval import PolicyKnowledgeRetrieval
from extensions.fabric.analytical_engine import AllowlistedAnalyticalEngine
from integration.authorization.transport import TransportAuthenticator
from integration.services.enterprise_operations import EnterpriseOperationsService
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE

EMPLOYEE_TOKEN = "FIXTURE-TOKEN-EMPLOYEE-00007"


def _measure(name: str, fn, *, samples: int = 5) -> dict[str, Any]:
    timings: list[float] = []
    for _ in range(samples):
        start = time.perf_counter()
        fn()
        timings.append((time.perf_counter() - start) * 1000)
    if not timings:
        return {"name": name, "observations": 0, "status": "unavailable"}
    timings.sort()
    return {
        "name": name,
        "observations": len(timings),
        "median_ms": statistics.median(timings),
        "p95_ms": timings[min(len(timings) - 1, int(len(timings) * 0.95))],
        "max_ms": max(timings),
        "environment": "local_deterministic_python",
        "production_sla_claimed": False,
    }


def collect_local_performance_report() -> dict[str, Any]:
    auth = TransportAuthenticator()
    identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
    assert identity
    ops = EnterpriseOperationsService()
    retrieval = PolicyKnowledgeRetrieval()
    analytics = AllowlistedAnalyticalEngine()

    measurements = [
        _measure(
            "knowledge_retrieval_latency",
            lambda: retrieval.retrieve(query="onboarding policy", persona_key="ordinary_employee"),
        ),
        _measure(
            "in_process_mcp_facade_latency",
            lambda: ops.invoke_tool(
                mcp_tool_name="nova_device_compliance_v1",
                arguments={"device_id": SCENARIO_B_DEVICE},
                identity=identity,
                transport="mcp",
            ),
        ),
        _measure(
            "analytical_query_latency",
            lambda: analytics.execute("Q-ENDPOINT-COMPLIANCE"),
        ),
    ]
    stdio_timings: list[float] = []
    try:
        from integration.mcp_stdio_client import mcp_call_tool_sync

        for _ in range(3):
            start = time.perf_counter()
            mcp_call_tool_sync(
                "nova_device_compliance_v1",
                {"device_id": SCENARIO_B_DEVICE},
                fixture_token=EMPLOYEE_TOKEN,
            )
            stdio_timings.append((time.perf_counter() - start) * 1000)
    except Exception:  # noqa: BLE001
        stdio_timings = []
    if stdio_timings:
        stdio_timings.sort()
        measurements.append(
            {
                "name": "mcp_stdio_transport_latency",
                "observations": len(stdio_timings),
                "median_ms": statistics.median(stdio_timings),
                "p95_ms": stdio_timings[-1],
                "max_ms": max(stdio_timings),
                "environment": "local_mcp_stdio_subprocess",
                "production_sla_claimed": False,
                "measurement_boundary": "Client subprocess via stdio MCP protocol",
            }
        )

    return {
        "synthetic": True,
        "local_measured_only": True,
        "proposed_production_slos": {
            "knowledge_retrieval_p95_ms_target": 3000,
            "note": "Illustrative M22 concept — unverified in production.",
        },
        "measurements": measurements,
    }