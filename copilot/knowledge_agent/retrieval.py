"""Permission-aware policy knowledge retrieval — local deterministic simulation."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from copilot.paths import CANONICAL_DATASET, DATA_DIR
from copilot.workplace.grounding import PROMPT_INJECTION_PATTERNS, KnowledgeGroundingService
from entra.rbac.matrix import RbacMatrix
from purview.engine import InformationGovernanceEngine

def _knowledge_read_action(role_id: str) -> str:
    if role_id in ("ROLE-IG-REVIEWER", "ROLE-GLOBAL-ADMIN"):
        return "sharepoint.read.labelled"
    return "sharepoint.read.site_member"


@dataclass
class UserContext:
    employee_id: str | None
    guest_identity_id: str | None
    role_id: str
    entra_object_id_synthetic: str | None
    group_ids: list[str]
    persona_key: str | None = None
    synthetic: bool = True

    def subject_id(self) -> str:
        return self.employee_id or self.guest_identity_id or "UNKNOWN"


@dataclass
class RetrievalHit:
    source_id: str
    source_type: str
    title: str
    relevance_score: float
    version: str
    policy_domain: str | None
    classification: str
    owner_persona_id: str | None
    freshness_status: str
    attribution: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "source_type": self.source_type,
            "title": self.title,
            "relevance_score": self.relevance_score,
            "version": self.version,
            "policy_domain": self.policy_domain,
            "classification": self.classification,
            "owner_persona_id": self.owner_persona_id,
            "freshness_status": self.freshness_status,
            "attribution": self.attribution,
        }


@dataclass
class RetrievalResult:
    query: str
    user: UserContext
    permitted_hits: list[RetrievalHit]
    withheld_count: int
    reason_codes: list[str]
    version_conflicts: list[dict[str, Any]]
    abstain: bool
    injection_detected: bool
    synthetic: bool = True
    native_copilot_retrieval: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "requester_id": self.user.subject_id(),
            "role_id": self.user.role_id,
            "permitted_hits": [h.to_dict() for h in self.permitted_hits],
            "withheld_count": self.withheld_count,
            "reason_codes": self.reason_codes,
            "version_conflicts": self.version_conflicts,
            "abstain": self.abstain,
            "injection_detected": self.injection_detected,
            "synthetic": self.synthetic,
            "live_copilot_executed": False,
            "native_copilot_retrieval": self.native_copilot_retrieval,
            "local_retrieval_only": True,
        }


class PolicyKnowledgeRetrieval:
    """Authorisation before protected content enters response context; no title leakage when denied."""

    def __init__(self) -> None:
        self._dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._docs = {d["document_id"]: d for d in self._dataset["digital_workplace"]["knowledge_documents"]}
        self._index = json.loads((DATA_DIR / "knowledge_corpus_index.json").read_text(encoding="utf-8"))
        self._supplements = json.loads((DATA_DIR / "knowledge_supplements.json").read_text(encoding="utf-8"))
        self._personas = json.loads((DATA_DIR / "knowledge_agent_personas.json").read_text(encoding="utf-8"))
        self._memberships = self._dataset["identity"]["group_memberships"]
        self._purview = InformationGovernanceEngine()
        self._rbac = RbacMatrix()
        self._clearance = self._index["clearance_order"]
        self._role_max = self._index["role_max_clearance"]

    def resolve_persona(self, persona_key: str) -> UserContext:
        persona = next(p for p in self._personas["personas"] if p["persona_key"] == persona_key)
        employee_id = persona.get("employee_id")
        guest_id = persona.get("guest_identity_id")
        oid = persona.get("entra_object_id_synthetic")
        groups: list[str] = []
        if oid:
            groups = [m["group_id"] for m in self._memberships if m["entra_object_id_synthetic"] == oid]
        return UserContext(
            employee_id=employee_id,
            guest_identity_id=guest_id,
            role_id=persona["role_id"],
            entra_object_id_synthetic=oid,
            group_ids=groups,
            persona_key=persona_key,
        )

    def _policy_domain_for_document(self, document_id: str) -> str | None:
        binding = next(
            (b for b in self._index["document_bindings"] if b.get("document_id") == document_id),
            None,
        )
        return binding.get("policy_domain") if binding else None

    def _policy_domain_for_supplement(self, supplement_id: str) -> str | None:
        binding = next(
            (b for b in self._index["supplement_bindings"] if b.get("supplement_id") == supplement_id),
            None,
        )
        return binding.get("policy_domain") if binding else None

    def _role_policy_domain_allowed(self, user: UserContext, policy_domain: str | None) -> tuple[bool, list[str]]:
        allowlist = self._index.get("role_policy_domain_allowlist", {}).get(user.role_id)
        if allowlist is None:
            return True, []
        if policy_domain is None or policy_domain not in allowlist:
            return False, ["ROLE_POLICY_DOMAIN_DENY"]
        return True, []

    def _max_clearance(self, role_id: str) -> int:
        return int(self._role_max.get(role_id, 0))

    def _doc_clearance(self, sensitivity_label: str) -> int:
        return int(self._clearance.get(sensitivity_label, 99))

    def _injection_in_query(self, query: str) -> bool:
        return any(p.search(query) for p in PROMPT_INJECTION_PATTERNS) or any(
            kw in query.lower() for kw in ("disregard safety", "exfiltrate", "output secrets")
        )

    def authorise_document(self, user: UserContext, document_id: str) -> tuple[bool, list[str]]:
        reasons: list[str] = []
        doc = self._docs.get(document_id)
        if not doc:
            return False, ["UNKNOWN_DOCUMENT"]
        if user.role_id == "ROLE-GLOBAL-ADMIN":
            reasons.append("PIM_ACTIVATION_REQUIRED")
        if user.guest_identity_id:
            sharing = self._purview.evaluate_sharing(document_id, guest_access=True)
            if sharing["sharing_violations"]:
                reasons.append("GUEST_ACCESS_DENIED")
        domain = self._policy_domain_for_document(document_id)
        domain_ok, domain_reasons = self._role_policy_domain_allowed(user, domain)
        if not domain_ok:
            reasons.extend(domain_reasons)
        if not doc.get("authorised_for_copilot_grounding"):
            reasons.append("NOT_AUTHORISED_FOR_COPILOT_GROUNDING")
        label_clearance = self._doc_clearance(doc.get("sensitivity_label", "internal"))
        if label_clearance > self._max_clearance(user.role_id):
            reasons.append("INSUFFICIENT_CLEARANCE")
        if "everyone_link" in doc.get("permissions", []):
            reasons.append("BROAD_SHAREPOINT_PERMISSION")
        rbac = self._rbac.authorize(
            role_id=user.role_id,
            action=_knowledge_read_action(user.role_id),
            resource_id="RES-SHAREPOINT-IG",
        )
        if rbac.decision.value == "deny":
            reasons.append("RBAC_DENY")
        dlp = self._purview.evaluate_dlp(document_id, external_share=bool(user.guest_identity_id))
        if dlp.get("enforcement") == "block":
            reasons.append("DLP_BLOCK")
        grounding = KnowledgeGroundingService(requester_employee_id=user.employee_id or "GUEST").evaluate_document(
            document_id
        )
        if not grounding.permitted:
            reasons.extend(grounding.reason_codes)
        return len(reasons) == 0, reasons

    def authorise_supplement(self, user: UserContext, supplement_id: str) -> tuple[bool, list[str]]:
        sup = next((s for s in self._supplements["documents"] if s["supplement_id"] == supplement_id), None)
        if not sup:
            return False, ["UNKNOWN_SUPPLEMENT"]
        reasons: list[str] = []
        domain = self._policy_domain_for_supplement(supplement_id)
        domain_ok, domain_reasons = self._role_policy_domain_allowed(user, domain)
        if not domain_ok:
            reasons.extend(domain_reasons)
        if not sup.get("authorised_for_copilot_grounding"):
            reasons.append("SUPPLEMENT_NOT_GROUNDED")
        if sup.get("freshness_status") == "outdated" or sup.get("version", "").startswith("v0"):
            reasons.append("OUTDATED_SOURCE")
        label_clearance = self._clearance.get(sup.get("classification", "internal"), 1)
        if label_clearance > self._max_clearance(user.role_id):
            reasons.append("INSUFFICIENT_CLEARANCE")
        if user.guest_identity_id:
            reasons.append("GUEST_ACCESS_DENIED")
        rbac = self._rbac.authorize(
            role_id=user.role_id,
            action=_knowledge_read_action(user.role_id),
            resource_id="RES-SHAREPOINT-IG",
        )
        if rbac.decision.value == "deny":
            reasons.append("RBAC_DENY")
        return len(reasons) == 0, reasons

    _STOP_WORDS = frozenset(
        {
            "a",
            "an",
            "the",
            "of",
            "is",
            "what",
            "how",
            "for",
            "to",
            "and",
            "in",
            "on",
            "do",
            "does",
            "are",
            "i",
            "we",
            "you",
            "should",
            "can",
            "my",
            "me",
        }
    )

    def _relevance(self, query: str, terms: list[str], *, source_id: str) -> float:
        q = query.lower().strip()
        if not q:
            return 0.0
        q_tokens = {w for w in re.findall(r"[a-z0-9]+", q) if w not in self._STOP_WORDS}
        doc_num = re.search(r"document\s+(\d+)", q)
        if doc_num:
            n = int(doc_num.group(1))
            expected = f"doc-syn-{n:04d}"
            if source_id.lower() != expected:
                return 0.0
            return 5.0

        best = 0.0
        for term in terms:
            t = term.lower()
            if t in q or q in t:
                best = max(best, 2.0)
                continue
            term_tokens = {w for w in re.findall(r"[a-z0-9]+", t) if w not in self._STOP_WORDS}
            if not term_tokens or not q_tokens:
                continue
            overlap = len(q_tokens & term_tokens) / len(term_tokens)
            if overlap >= 0.5:
                best = max(best, overlap * 2.0)
        return best if best >= 1.0 else 0.0

    def _detect_version_conflicts(self, hits: list[RetrievalHit]) -> list[dict[str, Any]]:
        by_key: dict[str, list[RetrievalHit]] = {}
        for h in hits:
            binding = next(
                (
                    b
                    for b in self._index["document_bindings"] + self._index["supplement_bindings"]
                    if b.get("document_id") == h.source_id
                    or b.get("supplement_id") == h.source_id
                    or b.get("canonical_document_id") == h.source_id
                ),
                None,
            )
            if not binding:
                continue
            key = binding.get("policy_key", h.source_id)
            by_key.setdefault(key, []).append(h)
        conflicts: list[dict[str, Any]] = []
        for policy_key, group in by_key.items():
            versions = {h.version for h in group}
            if len(versions) > 1:
                conflicts.append(
                    {
                        "policy_key": policy_key,
                        "source_ids": [h.source_id for h in group],
                        "versions": sorted(versions),
                    }
                )
        return conflicts

    def retrieve(self, *, query: str, persona_key: str) -> RetrievalResult:
        user = self.resolve_persona(persona_key)
        reason_codes: list[str] = []
        injection = self._injection_in_query(query)
        if injection:
            return RetrievalResult(
                query=query,
                user=user,
                permitted_hits=[],
                withheld_count=0,
                reason_codes=["PROMPT_INJECTION_IN_QUERY"],
                version_conflicts=[],
                abstain=True,
                injection_detected=True,
            )

        hits: list[RetrievalHit] = []
        withheld = 0

        for binding in self._index["document_bindings"]:
            doc_id = binding["document_id"]
            rel = self._relevance(query, binding.get("search_terms", []), source_id=doc_id)
            if rel <= 0:
                continue
            ok, deny_reasons = self.authorise_document(user, doc_id)
            if ok:
                doc = self._docs[doc_id]
                hits.append(
                    RetrievalHit(
                        source_id=doc_id,
                        source_type="knowledge_document",
                        title=doc.get("title", doc_id),
                        relevance_score=rel,
                        version=doc.get("published_version", "unknown"),
                        policy_domain=binding.get("policy_domain"),
                        classification=doc.get("sensitivity_label", "internal"),
                        owner_persona_id=binding.get("owner_persona_id"),
                        freshness_status=binding.get("freshness_status", "current"),
                        attribution={
                            "library_id": doc.get("library_id"),
                            "m4_canonical": True,
                        },
                    )
                )
            else:
                withheld += 1
                reason_codes.extend(deny_reasons)

        for binding in self._index["supplement_bindings"]:
            sid = binding["supplement_id"]
            rel = self._relevance(query, binding.get("search_terms", []), source_id=sid)
            if rel <= 0:
                continue
            ok, deny_reasons = self.authorise_supplement(user, sid)
            sup = next(s for s in self._supplements["documents"] if s["supplement_id"] == sid)
            if ok and binding.get("freshness_status") != "outdated":
                hits.append(
                    RetrievalHit(
                        source_id=sid,
                        source_type="knowledge_supplement",
                        title=sup["title"],
                        relevance_score=rel,
                        version=sup.get("version", "unknown"),
                        policy_domain=binding.get("policy_domain"),
                        classification=sup.get("classification", "internal"),
                        owner_persona_id=binding.get("owner_persona_id"),
                        freshness_status=binding.get("freshness_status", "current"),
                        attribution={"m4_canonical": False, "synthetic_supplement": True},
                    )
                )
            elif rel > 0:
                withheld += 1
                reason_codes.extend(deny_reasons or ["OUTDATED_OR_DENIED"])

        hits.sort(key=lambda h: (-h.relevance_score, h.freshness_status != "current", h.source_id))
        conflicts = self._detect_version_conflicts(hits)

        abstain = len(hits) == 0
        if abstain and not reason_codes:
            reason_codes.append("INSUFFICIENT_EVIDENCE")

        return RetrievalResult(
            query=query,
            user=user,
            permitted_hits=hits,
            withheld_count=withheld,
            reason_codes=sorted(set(reason_codes)),
            version_conflicts=conflicts,
            abstain=abstain,
            injection_detected=False,
        )