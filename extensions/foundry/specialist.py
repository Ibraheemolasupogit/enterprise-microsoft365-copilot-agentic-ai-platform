"""Foundry specialist service integrated with M17 orchestration boundaries (no second engine)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from copilot.knowledge_agent.retrieval import PolicyKnowledgeRetrieval
from extensions.foundry.contracts import SpecialistModelRequest, SpecialistModelResponse
from extensions.foundry.governance import ModelGovernance
from extensions.foundry.grounding import validate_evidence_items, verify_response_grounding
from extensions.foundry.providers.deterministic_fixture import DeterministicFixtureProvider
from extensions.observability.metrics import GLOBAL_EXTENSION_METRICS
from extensions.paths import DATA_DIR


class FoundrySpecialistService:
    """Model selection, provider dispatch, grounding and validation."""

    def __init__(self, provider: DeterministicFixtureProvider | None = None) -> None:
        self._governance = ModelGovernance()
        self._provider = provider or DeterministicFixtureProvider()
        self._retrieval = PolicyKnowledgeRetrieval()
        self._instruction_path = DATA_DIR / "system_instructions" / "specialist_operational_v1.json"

    def synthesise(self, request: SpecialistModelRequest) -> SpecialistModelResponse:
        instruction = json.loads(self._instruction_path.read_text(encoding="utf-8"))
        instruction_id = instruction["instruction_id"]

        selection = self._governance.select_model(
            use_case=request.use_case,
            data_classification=request.data_classification,
            region=request.region,
            requested_model_id=request.requested_model_id,
            requested_instruction_id=request.requested_instruction_id,
            untrusted_hint=request.prompt_injection_probe,
        )
        if not selection.ok or not selection.model_id:
            GLOBAL_EXTENSION_METRICS.record_model_policy_denial(selection.reason_codes)
            return SpecialistModelResponse(
                ok=False,
                model_id=request.requested_model_id or "",
                instruction_id=instruction_id,
                provider_id=self._provider.provider_id,
                synthetic_reasoning=True,
                summary="",
                reason_codes=selection.reason_codes,
                failure_class="MODEL_POLICY_DENIAL",
            )

        model = self._governance.get_model(selection.model_id)
        provider_name = (model or {}).get("provider", "deterministic_fixture")
        evidence_ok, evidence_reasons = validate_evidence_items(
            request.evidence_items,
            initiating_employee_id=request.initiating_employee_id,
        )
        if not evidence_ok:
            GLOBAL_EXTENSION_METRICS.record_grounding_incomplete()
            return SpecialistModelResponse(
                ok=False,
                model_id=selection.model_id,
                instruction_id=instruction_id,
                provider_id=self._provider.provider_id,
                synthetic_reasoning=True,
                summary="",
                reason_codes=evidence_reasons,
                failure_class="GROUNDING_INTEGRITY",
                human_escalation_required=True,
            )

        if provider_name != "deterministic_fixture":
            GLOBAL_EXTENSION_METRICS.record_model_policy_denial(["PROVIDER_NOT_AVAILABLE_LOCALLY"])
            return SpecialistModelResponse(
                ok=False,
                model_id=selection.model_id,
                instruction_id=instruction_id,
                provider_id=provider_name,
                synthetic_reasoning=True,
                summary="",
                reason_codes=["PROVIDER_NOT_AVAILABLE_LOCALLY"],
                failure_class="PROVIDER_UNAVAILABLE",
            )

        response = self._provider.invoke(request, model_id=selection.model_id, instruction_id=instruction_id)
        grounded_ok, grounded_reasons = verify_response_grounding(response, request.evidence_items)
        if response.ok and not grounded_ok:
            response.ok = False
            response.reason_codes = list(dict.fromkeys(response.reason_codes + grounded_reasons))
            response.failure_class = "GROUNDING_INTEGRITY"
            response.human_escalation_required = True
        if response.ok:
            GLOBAL_EXTENSION_METRICS.record_specialist_success(response.token_estimate)
        elif response.failure_class == "INVALID_STRUCTURED_OUTPUT":
            GLOBAL_EXTENSION_METRICS.record_structured_output_failure()
        elif response.failure_class == "GROUNDING_INCOMPLETE":
            GLOBAL_EXTENSION_METRICS.record_grounding_incomplete()
        else:
            GLOBAL_EXTENSION_METRICS.record_provider_failure(response.failure_class or "unknown")
        return response

    def enrich_evidence_with_knowledge(self, *, query: str, persona_key: str) -> list[dict[str, Any]]:
        hits = self._retrieval.retrieve(query=query, persona_key=persona_key)
        items: list[dict[str, Any]] = []
        for c in hits.permitted_hits[:3]:
            items.append(
                {
                    "evidence_id": c.source_id,
                    "source_id": c.source_id,
                    "authority": "M11_knowledge_index",
                    "excerpt_ref": c.title,
                }
            )
        return items

    def build_request_from_orchestration(
        self,
        *,
        initiating_employee_id: str,
        orchestration_evidence: list[dict[str, Any]],
        correlation_id: str,
    ) -> SpecialistModelRequest:
        knowledge = self.enrich_evidence_with_knowledge(
            query="clinical laptop troubleshooting escalation",
            persona_key="clinical_employee",
        )
        return SpecialistModelRequest(
            use_case="operational_incident_summarisation",
            data_classification="confidential",
            region="uksouth",
            initiating_employee_id=initiating_employee_id,
            evidence_items=orchestration_evidence + knowledge,
            token_budget=4096,
            correlation_id=correlation_id,
        )