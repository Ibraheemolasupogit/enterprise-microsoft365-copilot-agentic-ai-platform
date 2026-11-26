"""Simulated workplace productivity workflows across six M365 capability areas."""

from __future__ import annotations

import json
from typing import Any

from copilot.paths import DATA_DIR
from copilot.workplace.contracts import SourceReference, WorkplaceDraftOutput
from copilot.workplace.grounding import KnowledgeGroundingService
from copilot.workplace.kpi import ExecutiveKpiCalculator


class WorkplaceScenarioEngine:
    """Representative governed workflows — no live Microsoft 365 Copilot execution."""

    def __init__(self) -> None:
        self._fixtures = json.loads((DATA_DIR / "workplace_fixtures.json").read_text(encoding="utf-8"))
        self._grounding = KnowledgeGroundingService()
        self._use_cases = json.loads((DATA_DIR / "use_cases.json").read_text(encoding="utf-8"))["use_cases"]

    def run_all(self) -> dict[str, Any]:
        return {
            "synthetic": True,
            "live_copilot_executed": False,
            "disclaimer": "Simulated workplace scenarios for design validation only.",
            "capabilities": {
                "outlook": self.outlook_inbox_workflow().to_dict(),
                "teams": self.teams_meeting_workflow().to_dict(),
                "word": self.word_policy_workflow().to_dict(),
                "excel": self.excel_operations_workflow().to_dict(),
                "powerpoint": self.powerpoint_briefing_workflow().to_dict(),
                "copilot_chat": self.copilot_chat_discovery().to_dict(),
            },
        }

    def outlook_inbox_workflow(self) -> WorkplaceDraftOutput:
        mail = self._fixtures["outlook"]["message_set_id"]
        messages = self._fixtures["outlook"]["messages"]
        actions = [
            {"action_id": f"ACT-{i+1}", "summary": m["subject"], "owner_hint": m.get("suggested_owner")}
            for i, m in enumerate(messages)
            if m.get("requires_action")
        ]
        refs = [SourceReference(mail, "outlook_thread", m["message_id"]) for m in messages]
        return WorkplaceDraftOutput(
            capability="Outlook",
            use_case_id="UC-OUTLOOK-INBOX",
            status="draft_ready",
            draft_content={
                "thread_summary": self._fixtures["outlook"]["synthetic_summary"],
                "extracted_actions": actions,
                "draft_reply_id": "DRAFT-REPLY-SYN-001",
                "send_authorised": False,
            },
            source_references=refs,
            missing_evidence=["ATTACHMENT_CONTENT_NOT_MODELLED"] if any(m.get("has_attachment") for m in messages) else [],
        )

    def teams_meeting_workflow(self) -> WorkplaceDraftOutput:
        meeting = self._fixtures["teams"]["meeting_id"]
        transcript = self._fixtures["teams"]["transcript_segments"]
        decisions = [s for s in transcript if s.get("classification") == "decision"]
        action_items = [s for s in transcript if s.get("classification") == "action"]
        return WorkplaceDraftOutput(
            capability="Teams",
            use_case_id="UC-TEAMS-MEETING",
            status="draft_ready",
            draft_content={
                "meeting_summary": self._fixtures["teams"]["synthetic_summary"],
                "decisions": [{"text": d["text"], "owner": d.get("owner")} for d in decisions],
                "action_items": [{"text": a["text"], "owner": a.get("owner")} for a in action_items],
            },
            source_references=[SourceReference(meeting, "teams_transcript", s["segment_id"]) for s in transcript],
            missing_evidence=["RECORDER_CONSENT_LOG_NOT_IN_FIXTURE"],
        )

    def word_policy_workflow(self) -> WorkplaceDraftOutput:
        doc_id = self._fixtures["word"]["base_document_id"]
        grounding = self._grounding.evaluate_document(doc_id)
        missing: list[str] = []
        if not grounding.permitted:
            missing.append("GROUNDING_DENIED")
        return WorkplaceDraftOutput(
            capability="Word",
            use_case_id="UC-WORD-POLICY",
            status="draft_ready" if grounding.permitted else "blocked",
            draft_content={
                "document_id": doc_id,
                "revision_outline": self._fixtures["word"]["revision_outline"],
                "track_changes_simulated": True,
                "publish_authorised": False,
            },
            source_references=[SourceReference(doc_id, "sharepoint_document", doc_id)],
            missing_evidence=missing,
        )

    def excel_operations_workflow(self) -> WorkplaceDraftOutput:
        sheet = self._fixtures["excel"]
        kpi = ExecutiveKpiCalculator().calculate_all()
        interpretation = {
            "active_cases": next(v["value"] for v in kpi["kpis"] if v["kpi_id"] == "KPI-ACTIVE-CASES"),
            "pending_po_gbp": next(v["value"] for v in kpi["kpis"] if v["kpi_id"] == "KPI-PENDING-PO-GBP"),
            "note": "Interpretation references deterministic KPI engine — not LLM inference.",
        }
        return WorkplaceDraftOutput(
            capability="Excel",
            use_case_id="UC-EXCEL-OPS",
            status="draft_ready",
            draft_content={
                "workbook_id": sheet["workbook_id"],
                "pivot_summary": sheet["synthetic_pivot_summary"],
                "kpi_cross_check": interpretation,
            },
            source_references=[
                SourceReference(sheet["workbook_id"], "excel_workbook", None),
                SourceReference(kpi["report_pack_id"], "m4_report_pack", kpi["report_pack_id"]),
            ],
            missing_evidence=kpi["aggregate_missing_evidence"],
        )

    def powerpoint_briefing_workflow(self) -> WorkplaceDraftOutput:
        deck = self._fixtures["powerpoint"]
        return WorkplaceDraftOutput(
            capability="PowerPoint",
            use_case_id="UC-PPT-BOARD",
            status="draft_ready",
            draft_content={
                "deck_id": deck["deck_id"],
                "outline_slides": deck["outline_slides"],
                "speaker_notes_simulated": deck["speaker_notes_stub"],
                "publish_authorised": False,
            },
            source_references=[SourceReference(deck["deck_id"], "powerpoint_deck", deck["deck_id"])],
            missing_evidence=[],
        )

    def copilot_chat_discovery(self) -> WorkplaceDraftOutput:
        query = self._fixtures["copilot_chat"]["sample_query"]
        discovery = self._grounding.discover_knowledge(query)
        return WorkplaceDraftOutput(
            capability="Copilot Chat",
            use_case_id="UC-KNOWLEDGE-DISCOVERY",
            status="draft_ready",
            draft_content=discovery,
            source_references=[
                SourceReference(h["document_id"], "knowledge_document", h["document_id"])
                for h in discovery["permitted_hits"]
            ],
            missing_evidence=(
                ["WITHHELD_UNAUTHORISED_DOCUMENTS"]
                if discovery["withheld_document_ids"]
                else []
            ),
        )