"""Disabled Azure Foundry SDK adapter — reference only."""

from __future__ import annotations

from typing import Any

from extensions.foundry.contracts import SpecialistModelRequest, SpecialistModelResponse


class AzureFoundryReferenceAdapter:
    provider_id = "azure_foundry_reference"
    enabled = False

    def health(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "enabled": False,
            "status": "reference_architecture",
            "native_foundry_execution_verified": False,
            "reason": "External model APIs disabled in local milestone.",
        }

    def invoke(self, request: SpecialistModelRequest, *, model_id: str, instruction_id: str) -> SpecialistModelResponse:
        return SpecialistModelResponse(
            ok=False,
            model_id=model_id,
            instruction_id=instruction_id,
            provider_id=self.provider_id,
            synthetic_reasoning=False,
            summary="",
            reason_codes=["FOUNDRY_SDK_ADAPTER_DISABLED"],
            failure_class="REFERENCE_ONLY",
        )