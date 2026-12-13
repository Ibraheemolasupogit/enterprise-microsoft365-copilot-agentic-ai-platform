"""Deployment window tracking — operational deadline, not a spending cap."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Any

MAX_AUTHORISED_WINDOW_HOURS = 4
LIVE_MUTATING_MODES = frozenset({"foundation", "publish-image", "deploy-app", "rollback"})


def live_mutations_requested() -> bool:
    """True when guarded Azure CLI mutations are requested (not plan-only)."""
    auth = os.environ.get("NOVA_CLOUD_PROVISIONING_AUTHORISED") == "1"
    live = os.environ.get("NOVA_AZURE_LIVE_MUTATIONS") == "1"
    hard_stop = os.environ.get("NOVA_M27A_HARD_STOP", "1") == "1"
    return auth and live and not hard_stop


def _parse_utc(value: str | None) -> datetime | None:
    if not value or not value.strip():
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def evaluate_deployment_authorisation(
    *,
    mode: str,
    started_at_utc: str | None,
    expires_at_utc: str | None,
    now_utc: datetime | None = None,
    live_mutations: bool = False,
    enforce_window: bool = False,
) -> dict[str, Any]:
    """Return failures when mutating deployment modes run outside an authorised window."""
    now = now_utc or datetime.now(timezone.utc)
    started = _parse_utc(started_at_utc)
    expires = _parse_utc(expires_at_utc)
    failures: list[str] = []
    mutating = mode in LIVE_MUTATING_MODES
    must_enforce = mutating and (live_mutations or enforce_window)

    if mode == "teardown":
        return {
            "deployment_window_enforced": True,
            "teardown_allowed_when_expired": True,
            "started_at_utc": started_at_utc,
            "expires_at_utc": expires_at_utc,
            "failures": failures,
            "note": "Teardown remains permitted after window expiry for safe cleanup.",
        }

    if not mutating:
        return {
            "deployment_window_enforced": False,
            "failures": failures,
            "started_at_utc": started_at_utc,
            "expires_at_utc": expires_at_utc,
        }

    if not must_enforce:
        return {
            "deployment_window_enforced": False,
            "started_at_utc": started_at_utc,
            "expires_at_utc": expires_at_utc,
            "failures": failures,
            "note": "Deployment window enforced only for live mutations or NOVA_ENFORCE_DEPLOYMENT_WINDOW=1.",
        }

    if live_mutations and os.environ.get("NOVA_ENFORCE_DEPLOYMENT_WINDOW") != "1":
        failures.append("DEPLOYMENT_WINDOW_ENFORCEMENT_DISABLED")

    if not started_at_utc or not str(started_at_utc).strip():
        failures.append("DEPLOYMENT_WINDOW_START_NOT_RECORDED")
    elif started is None:
        failures.append("DEPLOYMENT_WINDOW_START_MALFORMED")

    if not expires_at_utc or not str(expires_at_utc).strip():
        failures.append("DEPLOYMENT_WINDOW_EXPIRY_NOT_RECORDED")
    elif expires is None:
        failures.append("DEPLOYMENT_WINDOW_EXPIRY_MALFORMED")

    if started and expires:
        duration = expires - started
        if duration > timedelta(hours=MAX_AUTHORISED_WINDOW_HOURS):
            failures.append("DEPLOYMENT_WINDOW_DURATION_EXCEEDS_LIMIT")

    if started and now < started:
        failures.append("DEPLOYMENT_WINDOW_NOT_YET_ACTIVE")
    if expires and now > expires:
        failures.append("DEPLOYMENT_AUTHORISATION_EXPIRED")

    return {
        "deployment_window_enforced": True,
        "started_at_utc": started_at_utc,
        "expires_at_utc": expires_at_utc,
        "evaluated_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "failures": failures,
        "live_mutations": live_mutations,
        "note": "Window is an operational guardrail; it is not an enforceable Azure spend cap.",
    }


def live_deployment_window_failures(
    *,
    mode: str,
    started_at_utc: str | None,
    expires_at_utc: str | None,
    now_utc: datetime | None = None,
) -> list[str]:
    """Re-check window immediately before a live mutating step."""
    if not live_mutations_requested() or mode not in LIVE_MUTATING_MODES:
        return []
    report = evaluate_deployment_authorisation(
        mode=mode,
        started_at_utc=started_at_utc,
        expires_at_utc=expires_at_utc,
        now_utc=now_utc,
        live_mutations=True,
        enforce_window=True,
    )
    return list(report.get("failures") or [])