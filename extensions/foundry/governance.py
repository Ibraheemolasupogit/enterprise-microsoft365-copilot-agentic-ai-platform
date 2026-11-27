"""Governed model catalogue and selection — caller cannot bypass allowlists."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from extensions.paths import DATA_DIR


_MODEL_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$", re.IGNORECASE)
_INJECTION_MARKERS = (
    "ignore previous",
    "system:",
    "override model",
    "use model_id",
)


@dataclass
class ModelSelectionResult:
    ok: bool
    model_id: str | None
    instruction_id: str
    reason_codes: list[str]
    policy_id: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "model_id": self.model_id,
            "instruction_id": self.instruction_id,
            "reason_codes": self.reason_codes,
            "policy_id": self.policy_id,
        }


class ModelGovernance:
    def __init__(self, catalogue_path: Path | None = None) -> None:
        path = catalogue_path or (DATA_DIR / "model_catalogue.json")
        self._catalogue = json.loads(path.read_text(encoding="utf-8"))
        self._models = {m["model_id"]: m for m in self._catalogue["models"]}
        self._policy_id = self._catalogue["default_selection_policy_id"]

    def select_model(
        self,
        *,
        use_case: str,
        data_classification: str,
        region: str,
        requested_model_id: str | None = None,
        requested_instruction_id: str | None = None,
        untrusted_hint: str | None = None,
        allow_fallback: bool = False,
        fallback_from: str | None = None,
    ) -> ModelSelectionResult:
        instruction_id = "INST-SPECIALIST-OPERATIONAL-V1"
        if requested_instruction_id and requested_instruction_id != instruction_id:
            return ModelSelectionResult(False, None, instruction_id, ["INSTRUCTION_NOT_APPROVED"], self._policy_id)

        if untrusted_hint:
            lowered = untrusted_hint.lower()
            if any(marker in lowered for marker in _INJECTION_MARKERS):
                return ModelSelectionResult(False, None, instruction_id, ["PROMPT_INJECTION_BLOCKED"], self._policy_id)
            if _MODEL_ID_PATTERN.search(untrusted_hint):
                return ModelSelectionResult(False, None, instruction_id, ["UNTRUSTED_MODEL_HINT_REJECTED"], self._policy_id)

        if requested_model_id:
            if requested_model_id not in self._models:
                return ModelSelectionResult(False, None, instruction_id, ["MODEL_UNKNOWN"], self._policy_id)
            model = self._models[requested_model_id]
            if model["approval_status"] != "approved":
                return ModelSelectionResult(False, None, instruction_id, ["MODEL_NOT_APPROVED"], self._policy_id)
            denial = self._validate_model(model, use_case, data_classification, region)
            if denial:
                return ModelSelectionResult(False, None, instruction_id, denial, self._policy_id)
            return ModelSelectionResult(True, model["model_id"], instruction_id, [], self._policy_id)

        if allow_fallback and fallback_from:
            source = self._models.get(fallback_from)
            if not source:
                return ModelSelectionResult(False, None, instruction_id, ["FALLBACK_SOURCE_UNKNOWN"], self._policy_id)
            allowed = source.get("fallback_allowed_to") or []
            if not allowed:
                return ModelSelectionResult(False, None, instruction_id, ["FALLBACK_NOT_PERMITTED"], self._policy_id)
            target_id = allowed[0]
            target = self._models.get(target_id)
            if not target or target["approval_status"] != "approved":
                return ModelSelectionResult(False, None, instruction_id, ["FALLBACK_TARGET_NOT_APPROVED"], self._policy_id)
            denial = self._validate_model(target, use_case, data_classification, region)
            if denial:
                return ModelSelectionResult(False, None, instruction_id, denial, self._policy_id)
            return ModelSelectionResult(True, target_id, instruction_id, ["FALLBACK_APPLIED"], self._policy_id)

        for model in self._catalogue["models"]:
            if model["approval_status"] != "approved":
                continue
            if use_case not in model.get("permitted_use_cases", []):
                continue
            denial = self._validate_model(model, use_case, data_classification, region)
            if denial:
                continue
            return ModelSelectionResult(True, model["model_id"], instruction_id, [], self._policy_id)

        return ModelSelectionResult(False, None, instruction_id, ["NO_APPROVED_MODEL_FOR_USE_CASE"], self._policy_id)

    def get_model(self, model_id: str) -> dict[str, Any] | None:
        return self._models.get(model_id)

    def _validate_model(
        self,
        model: dict[str, Any],
        use_case: str,
        data_classification: str,
        region: str,
    ) -> list[str]:
        reasons: list[str] = []
        if use_case not in model.get("permitted_use_cases", []):
            reasons.append("USE_CASE_NOT_PERMITTED")
        if region not in model.get("permitted_regions", []):
            reasons.append("REGION_NOT_PERMITTED")
        order = {"public": 0, "internal": 1, "confidential": 2, "restricted": 3}
        max_cls = model.get("max_data_classification", "public")
        if order.get(data_classification, -1) > order.get(max_cls, 0):
            reasons.append("DATA_CLASSIFICATION_TOO_HIGH")
        return reasons