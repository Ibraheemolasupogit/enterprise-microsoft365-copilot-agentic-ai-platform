"""Model provider abstraction."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from extensions.foundry.contracts import SpecialistModelRequest, SpecialistModelResponse


class ModelProvider(ABC):
    provider_id: str

    @abstractmethod
    def invoke(self, request: SpecialistModelRequest, *, model_id: str, instruction_id: str) -> SpecialistModelResponse:
        ...

    @abstractmethod
    def health(self) -> dict[str, Any]:
        ...