"""Synthetic browser session for M18 UI — avoids echoing fixture tokens in HTML."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from http.cookies import SimpleCookie
from pathlib import Path
from typing import Any

from extensions.custom_app.auth import CustomAppAuthenticator
from extensions.paths import DATA_DIR

SESSION_COOKIE = "nova_m18_session"
CSRF_COOKIE = "nova_m18_csrf"
SESSION_TTL_SECONDS = 900


@dataclass
class UiSession:
    session_id: str
    fixture_token: str
    employee_id: str | None
    issued_at: float
    csrf_token: str


class UiSessionManager:
    def __init__(self, authenticator: CustomAppAuthenticator | None = None) -> None:
        config = json.loads((DATA_DIR / "auth_fixtures.json").read_text(encoding="utf-8"))
        self._session_secret = config.get("ui_session_secret", "SYNTHETIC-UI-SESSION-SECRET-LOCAL-ONLY")
        self._auth = authenticator or CustomAppAuthenticator()

    def _sign(self, payload: str) -> str:
        return hmac.new(self._session_secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()

    def establish_session(self, fixture_token: str) -> tuple[bool, UiSession | None, list[str]]:
        auth = self._auth.authenticate({"Authorization": f"Bearer {fixture_token}"})
        if not auth.ok or not auth.identity:
            return False, None, auth.reason_codes
        session_id = secrets.token_hex(16)
        csrf = secrets.token_urlsafe(24)
        session = UiSession(
            session_id=session_id,
            fixture_token=fixture_token,
            employee_id=auth.identity.employee_id,
            issued_at=time.time(),
            csrf_token=csrf,
        )
        return True, session, []

    def session_cookie_value(self, session: UiSession) -> str:
        payload = json.dumps(
            {
                "sid": session.session_id,
                "exp": session.issued_at + SESSION_TTL_SECONDS,
                "emp": session.employee_id,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return f"{payload}|{self._sign(payload)}"

    def parse_session_cookie(self, cookie_value: str | None) -> UiSession | None:
        if not cookie_value or "|" not in cookie_value:
            return None
        payload, signature = cookie_value.rsplit("|", 1)
        if not hmac.compare_digest(self._sign(payload), signature):
            return None
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            return None
        if float(data.get("exp", 0)) < time.time():
            return None
        return UiSession(
            session_id=str(data["sid"]),
            fixture_token="",
            employee_id=data.get("emp"),
            issued_at=float(data.get("exp", 0)) - SESSION_TTL_SECONDS,
            csrf_token="",
        )

    def bind_fixture_to_session(self, session: UiSession, fixture_token: str) -> UiSession:
        session.fixture_token = fixture_token
        return session

    def validate_csrf(self, session: UiSession, submitted: str | None) -> bool:
        if not submitted or not session.csrf_token:
            return False
        return hmac.compare_digest(submitted, session.csrf_token)

    def set_cookies_on_response(self, session: UiSession) -> list[tuple[str, str, dict[str, Any]]]:
        session_val = self.session_cookie_value(session)
        attrs = {
            "HttpOnly": True,
            "SameSite": "Strict",
            "Path": "/",
            "Max-Age": str(SESSION_TTL_SECONDS),
        }
        return [
            (SESSION_COOKIE, session_val, attrs),
            (CSRF_COOKIE, session.csrf_token, {**attrs, "HttpOnly": False}),
        ]