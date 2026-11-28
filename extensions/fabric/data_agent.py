"""Governed Fabric-style data agent — allowlisted questions only."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from extensions.fabric.analytical_engine import AllowlistedAnalyticalEngine
from extensions.observability.metrics import GLOBAL_EXTENSION_METRICS
from extensions.paths import DATA_DIR


QUESTION_MAP = {
    "operational_sla_at_risk": "Q-SLA-AT-RISK",
    "endpoint_compliance_position": "Q-ENDPOINT-COMPLIANCE",
    "procurement_commitments_attention": "Q-PROCUREMENT-ATTENTION",
    "copilot_rollout_evidence": "Q-COPILOT-ROLLOUT-EVIDENCE",
    "partner_exceptions_unresolved": "Q-PARTNER-EXCEPTIONS-OPEN",
    "budget_commitments": "Q-BUDGET-COMMITMENTS",
    "security_incident_trend": "Q-SECURITY-INCIDENT-TREND",
    "workorder_turnaround": "Q-WORKORDER-TURNAROUND",
    "service_case_performance": "Q-SERVICE-CASE-PERFORMANCE",
    "inventory_availability": "Q-INVENTORY-AVAILABILITY",
}


@dataclass
class AnalyticalQuestion:
    question_key: str
    business_terms: list[str] = field(default_factory=list)
    correlation_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "question_key": self.question_key,
            "business_terms": self.business_terms,
            "correlation_id": self.correlation_id,
        }


@dataclass
class AnalyticalAnswer:
    ok: bool
    question_key: str
    query_id: str | None
    terminology_resolved: dict[str, str]
    result: dict[str, Any] | None = None
    abstained: bool = False
    reason_codes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "question_key": self.question_key,
            "query_id": self.query_id,
            "terminology_resolved": self.terminology_resolved,
            "result": self.result,
            "abstained": self.abstained,
            "reason_codes": self.reason_codes,
            "synthetic": True,
            "native_fabric_data_agent_verified": False,
        }


class GovernedFabricDataAgent:
    def __init__(self) -> None:
        self._engine = AllowlistedAnalyticalEngine()
        self._access = json.loads((DATA_DIR / "analytical_access.json").read_text(encoding="utf-8"))
        self._semantic = json.loads((DATA_DIR / "semantic_contracts.json").read_text(encoding="utf-8"))
        self._terminology = self._semantic.get("governed_terminology", {})

    def answer(self, question: AnalyticalQuestion, *, analytical_role_id: str) -> AnalyticalAnswer:
        query_id = QUESTION_MAP.get(question.question_key)
        if not query_id:
            GLOBAL_EXTENSION_METRICS.record_abstention()
            return AnalyticalAnswer(
                ok=False,
                question_key=question.question_key,
                query_id=None,
                terminology_resolved=self._resolve_terms(question.business_terms),
                abstained=True,
                reason_codes=["UNSUPPORTED_QUESTION"],
            )

        perms = self._access.get("role_query_permissions", {}).get(analytical_role_id)
        if not perms or query_id not in perms.get("allowed_query_ids", []):
            GLOBAL_EXTENSION_METRICS.record_analytical_denied()
            return AnalyticalAnswer(
                ok=False,
                question_key=question.question_key,
                query_id=query_id,
                terminology_resolved=self._resolve_terms(question.business_terms),
                reason_codes=["ANALYTICAL_ACCESS_DENIED"],
            )

        catalogue = json.loads((DATA_DIR / "query_catalogue.json").read_text(encoding="utf-8"))
        entry = next((q for q in catalogue["queries"] if q["query_id"] == query_id), {})
        denied_tags = set(perms.get("denied_metric_tags", []))
        query_tags = set(entry.get("metric_tags", []))
        if denied_tags & query_tags:
            GLOBAL_EXTENSION_METRICS.record_analytical_denied()
            return AnalyticalAnswer(
                ok=False,
                question_key=question.question_key,
                query_id=query_id,
                terminology_resolved=self._resolve_terms(question.business_terms),
                reason_codes=["RESTRICTED_METRIC_TAG"],
            )

        result = self._engine.execute(query_id)
        filtered_metrics = self._filter_metrics(result.metrics, denied_tags)
        payload = getattr(result, "_temporal_payload", None) or result.to_dict()
        payload["metrics"] = filtered_metrics
        if payload.get("temporal", {}).get("staleness_state") == "stale" and payload.get("presented_as_current") is False:
            return AnalyticalAnswer(
                ok=False,
                question_key=question.question_key,
                query_id=query_id,
                terminology_resolved=self._resolve_terms(question.business_terms),
                reason_codes=list(payload.get("reason_codes") or ["STALE_EVIDENCE_NOT_CURRENT"]),
                result=payload,
                abstained=True,
            )
        return AnalyticalAnswer(
            ok=result.ok,
            question_key=question.question_key,
            query_id=query_id,
            terminology_resolved=self._resolve_terms(question.business_terms),
            result=payload,
        )

    def _resolve_terms(self, terms: list[str]) -> dict[str, str]:
        resolved: dict[str, str] = {}
        for term in terms:
            resolved[term] = self._terminology.get(term, f"unmapped_term:{term}")
        return resolved

    def _filter_metrics(self, metrics: list[dict[str, Any]], denied_tags: set[str]) -> list[dict[str, Any]]:
        if "finance_detail" in denied_tags:
            return [m for m in metrics if m.get("metric_id") != "METRIC-HR-PAYROLL-VARIANCE"]
        return metrics