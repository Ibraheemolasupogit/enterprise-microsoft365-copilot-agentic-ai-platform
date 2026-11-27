"""Scenario F extension — specialist analytical task without repeating full M17 flow."""

from __future__ import annotations

import uuid
from typing import Any

from intune.scenarios.scenario_b import SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE
from extensions.fabric.data_agent import AnalyticalQuestion, GovernedFabricDataAgent
from extensions.foundry.specialist import FoundrySpecialistService
from multi_agent.a2a.client_bridge import A2ADelegationClient
from multi_agent.a2a.server_pool import SpecialistServerPool
from multi_agent.orchestration.engine import MultiAgentOrchestrator
from multi_agent.paths import ORCHESTRATION_DB


class SpecialistIntelligenceScenarioF:
    SCENARIO_KEY = "SCEN-F-specialist-intelligence-extension"

    def __init__(self) -> None:
        self._pool = SpecialistServerPool()
        self._analytics = GovernedFabricDataAgent()
        self._foundry = FoundrySpecialistService()

    def run(self) -> dict[str, Any]:
        endpoints = self._pool.start()
        try:
            orchestrator = MultiAgentOrchestrator(ORCHESTRATION_DB)
            correlation_id = f"CORR-SCEN-F-EXT-{uuid.uuid4().hex[:8].upper()}"
            partial = orchestrator.run_orchestration(
                message="Specialist extension — governed analytical synthesis for ward endpoint",
                initiating_employee_id=SCENARIO_B_EMPLOYEE,
                device_id=SCENARIO_B_DEVICE,
                correlation_id=correlation_id,
                include_denial_probe=False,
            )

            analytical = self._analytics.answer(
                AnalyticalQuestion(question_key="endpoint_compliance_position", business_terms=["endpoint_compliance"]),
                analytical_role_id="ROLE-HELPDESK",
            )

            client = A2ADelegationClient()
            import asyncio

            delegation = asyncio.run(
                client.delegate_skill(
                    from_agent_id="AGENT-SYN-OPS",
                    to_agent_id="AGENT-SYN-KNOWLEDGE",
                    skill_id="policy_knowledge_query",
                    envelope={"query": "clinical laptop troubleshooting policy", "persona_key": "clinical_employee"},
                    delegation_chain=["AGENT-SYN-OPS"],
                    delegation_depth=1,
                    fixture_token="FIXTURE-TOKEN-A2A-OPS",
                    initiating_employee_id=SCENARIO_B_EMPLOYEE,
                    orchestration_id=partial.get("orchestration_id", "ORCH-EXT"),
                    correlation_id=correlation_id,
                )
            )

            evidence = [
                {
                    "source_id": "multi_agent/output/scenario_f_multi_agent_operations.json",
                    "authority": "M17_orchestration",
                    "excerpt_ref": "delegation",
                },
                {
                    "source_id": "Q-ENDPOINT-COMPLIANCE",
                    "authority": "M18_analytical",
                    "excerpt_ref": "metric",
                },
            ]
            request = self._foundry.build_request_from_orchestration(
                initiating_employee_id=SCENARIO_B_EMPLOYEE,
                orchestration_evidence=evidence,
                correlation_id=correlation_id,
            )
            synthesis = self._foundry.synthesise(request)

            mcp_path_executed = bool((partial.get("aggregated_response") or {}).get("mcp_path_executed"))
            synthetic_reasoning = (
                synthesis.synthetic_reasoning if hasattr(synthesis, "synthetic_reasoning") else bool(synthesis.get("synthetic_reasoning"))
            )
            passed = (
                partial.get("passed")
                and analytical.ok
                and delegation.get("ok")
                and synthesis.ok
                and mcp_path_executed
                and synthetic_reasoning
            )
            synthesis_payload = synthesis.to_dict() if hasattr(synthesis, "to_dict") else synthesis
            return {
                "scenario_key": self.SCENARIO_KEY,
                "passed": passed,
                "correlation_id": correlation_id,
                "orchestration_partial": partial,
                "a2a_delegation": delegation,
                "mcp_path_executed": mcp_path_executed,
                "mcp_protocol_executed": mcp_path_executed,
                "analytical_answer": analytical.to_dict(),
                "foundry_synthesis": synthesis_payload,
                "specialist_endpoints": endpoints,
                "synthetic": True,
                "a2a_protocol_executed": bool(delegation.get("ok")),
                "execution_path": [
                    "multi_agent.orchestration",
                    "a2a.jsonrpc.delegation",
                    "m16.mcp_stdio",
                    "extensions.fabric.data_agent",
                    "extensions.foundry.specialist",
                ],
            }
        finally:
            self._pool.shutdown()