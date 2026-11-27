"""Cross-domain organisational context contracts — complementary to Frontier portfolio."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class CrossDomainContextEnvelope:
    business_entity_id: str
    metric_definitions: dict[str, str]
    source_authority: str
    data_classification: str
    actor_permissions: list[str]
    temporal_context_utc: str
    provenance: list[str] = field(default_factory=list)
    uncertainty_notes: list[str] = field(default_factory=list)
    graph_work_iq_ref: str | None = None
    fabric_iq_ref: str | None = None
    foundry_iq_ref: str | None = None
    native_iq_verified: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "business_entity_id": self.business_entity_id,
            "metric_definitions": self.metric_definitions,
            "source_authority": self.source_authority,
            "data_classification": self.data_classification,
            "actor_permissions": self.actor_permissions,
            "temporal_context_utc": self.temporal_context_utc,
            "provenance": self.provenance,
            "uncertainty_notes": self.uncertainty_notes,
            "organizational_intelligence_refs": {
                "work_iq": self.graph_work_iq_ref,
                "fabric_iq": self.fabric_iq_ref,
                "foundry_iq": self.foundry_iq_ref,
                "native_microsoft_iq_verified": self.native_iq_verified,
            },
            "synthetic_local_implementation": True,
        }


def build_representative_envelope(
    *,
    business_entity_id: str,
    metric_id: str,
    metric_definition: str,
    source_authority: str,
    data_classification: str,
    actor_permissions: list[str],
) -> CrossDomainContextEnvelope:
    return CrossDomainContextEnvelope(
        business_entity_id=business_entity_id,
        metric_definitions={metric_id: metric_definition},
        source_authority=source_authority,
        data_classification=data_classification,
        actor_permissions=actor_permissions,
        temporal_context_utc=datetime.now(timezone.utc).isoformat(),
        provenance=[source_authority],
        uncertainty_notes=["local_simulation_only"],
        graph_work_iq_ref="reference:work_iq_graph_connector",
        fabric_iq_ref="reference:fabric_semantic_model",
        foundry_iq_ref="reference:foundry_specialist_index",
        native_iq_verified=False,
    )