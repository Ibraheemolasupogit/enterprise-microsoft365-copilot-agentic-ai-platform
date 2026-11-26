"""Scenario F — Multi-Agent Enterprise Operations (clinical laptop failure)."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from intune.scenarios.scenario_b import SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE
from multi_agent.a2a.server_pool import SpecialistServerPool
from multi_agent.orchestration.engine import MultiAgentOrchestrator
from multi_agent.paths import ORCHESTRATION_DB


class ScenarioFMultiAgentOperations:
    SCENARIO_KEY = "SCEN-F-multi-agent-enterprise-ops"

    def __init__(self, orchestration_db: Path | None = None) -> None:
        self._db_path = orchestration_db or ORCHESTRATION_DB
        self._pool = SpecialistServerPool()

    def run(self) -> dict[str, Any]:
        endpoints = self._pool.start()
        try:
            orchestrator = MultiAgentOrchestrator(self._db_path)
            orchestrator.reset()
            correlation_id = f"CORR-SCEN-F-{uuid.uuid4().hex[:8].upper()}"
            idem_key = f"scen-f-device-assessment-{uuid.uuid4().hex[:8]}"
            result = orchestrator.run_orchestration(
                message="Clinical laptop failure — ward endpoint non-responsive and SLA pressure",
                initiating_employee_id=SCENARIO_B_EMPLOYEE,
                device_id=SCENARIO_B_DEVICE,
                correlation_id=correlation_id,
                include_denial_probe=True,
                duplicate_idempotency_key=idem_key,
            )
            duplicate_evidence = orchestrator.exercise_duplicate_suppression(
                orchestration_id=result["orchestration_id"],
                initiating_employee_id=SCENARIO_B_EMPLOYEE,
                correlation_id=correlation_id,
                idempotency_key=idem_key,
            )
            recovery = orchestrator.recover_orchestration(result["orchestration_id"])
            return {
                "scenario_key": self.SCENARIO_KEY,
                "synthetic": True,
                "passed": result.get("passed") and recovery.get("ok"),
                "specialist_endpoints": endpoints,
                "primary_execution": result,
                "duplicate_submission": duplicate_evidence,
                "restart_recovery": recovery,
                "disclaimer": "Scenario F uses genuine local A2A JSON-RPC delegation; business effects remain simulated.",
            }
        finally:
            self._pool.shutdown()