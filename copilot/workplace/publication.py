"""Separate draft generation, human review and publication authorisation."""

from __future__ import annotations

from copilot.workplace.contracts import PublicationDecision, WorkplaceDraftOutput


class WorkplacePublicationAuthorization:
    """Draft outputs must not auto-send, publish or approve transactions."""

    def authorize_publication(
        self,
        draft: WorkplaceDraftOutput,
        *,
        action: str,
        human_review_completed: bool = False,
        human_approval_recorded: bool = False,
        external_share: bool = False,
    ) -> PublicationDecision:
        reasons: list[str] = []
        if not human_review_completed:
            reasons.append("HUMAN_REVIEW_REQUIRED")
        if action in ("send_email", "publish_document", "approve_transaction"):
            if not human_approval_recorded:
                reasons.append("HUMAN_APPROVAL_REQUIRED")
        if external_share:
            reasons.append("EXTERNAL_SHARE_REQUIRES_IG_REVIEW")
        if draft.missing_evidence and action == "publish_document":
            reasons.append("MISSING_EVIDENCE")
        permitted = len(reasons) == 0
        return PublicationDecision(
            action=action,
            permitted=permitted,
            reason_codes=reasons,
            human_approval_recorded=human_approval_recorded,
        )