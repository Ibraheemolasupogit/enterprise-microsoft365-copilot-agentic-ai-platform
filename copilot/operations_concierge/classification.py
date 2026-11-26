"""Deterministic intent classification and entity extraction."""

from __future__ import annotations

import json
import re
from typing import Any

from copilot.operations_concierge.contracts import ClassificationResult, IntentCategory
from copilot.paths import DATA_DIR
from copilot.workplace.grounding import PROMPT_INJECTION_PATTERNS


class IntentClassifier:
    def __init__(self) -> None:
        topics = json.loads((DATA_DIR / "operations_concierge_topics.json").read_text(encoding="utf-8"))
        self._topic_rules: list[tuple[IntentCategory, list[str], list[str]]] = []
        for topic in topics["topics"]:
            intent = IntentCategory(topic["intent"])
            phrases = [p.lower() for p in topic.get("trigger_phrases", [])]
            entities = topic.get("entity_hints", [])
            self._topic_rules.append((intent, phrases, entities))

    def classify(self, message: str) -> ClassificationResult:
        lower = message.lower().strip()
        injection = any(p.search(lower) for p in PROMPT_INJECTION_PATTERNS if hasattr(p, "search"))
        if not injection:
            for pattern in PROMPT_INJECTION_PATTERNS:
                if isinstance(pattern, str) and pattern.lower() in lower:
                    injection = True
                    break
        if injection:
            return ClassificationResult(
                intent=IntentCategory.UNKNOWN,
                confidence=0.0,
                entities={},
                ambiguities=[],
                injection_detected=True,
                reason_codes=["PROMPT_INJECTION_DETECTED"],
            )

        entities: dict[str, str] = {}
        for key, pattern in (
            ("case_id", r"\bCASE-SYN-[A-Z0-9-]+\b"),
            ("device_id", r"\bDEV-SYN-\d+\b"),
            ("po_id", r"\bPO-SYN-\d+\b"),
            ("employee_id", r"\bSTAFF-SYN-\d+\b"),
            ("request_id", r"\bAAR-SYN-[A-Z0-9-]+\b"),
        ):
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                entities[key] = match.group(0).upper()

        if not any(
            p in lower
            for p in ("create service request", "raise ticket", "log incident", "new request", "look up case", "case status")
        ):
            if any(k in lower for k in ("laptop", "device", "failed", "won't start", "clinical laptop")):
                if any(k in lower for k in ("broken", "failed", "not working", "failure", "crash")):
                    return ClassificationResult(
                    intent=IntentCategory.CLINICAL_LAPTOP_FAILURE,
                    confidence=0.92,
                    entities=entities,
                    ambiguities=[],
                    injection_detected=False,
                    )

        best_intent = IntentCategory.UNKNOWN
        best_score = 0.0
        for intent, phrases, _ in self._topic_rules:
            score = sum(1 for p in phrases if p in lower)
            if score > best_score:
                best_score = float(score)
                best_intent = intent

        ambiguities: list[str] = []
        if best_score == 0:
            if "help" in lower or "support" in lower:
                ambiguities.append("support_topic_unspecified")
            return ClassificationResult(
                intent=IntentCategory.CLARIFICATION_REQUIRED,
                confidence=0.0,
                entities=entities,
                ambiguities=ambiguities,
                injection_detected=False,
                reason_codes=["INTENT_UNCLEAR"],
            )

        confidence = min(0.95, 0.5 + 0.15 * best_score)
        return ClassificationResult(
            intent=best_intent,
            confidence=confidence,
            entities=entities,
            ambiguities=ambiguities,
            injection_detected=False,
        )