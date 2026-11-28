"""Lightweight local web interface for governed agent ecosystem access."""

from __future__ import annotations

import json
import re
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse, unquote_plus

from extensions.custom_app.approval_guard import attempt_transaction_from_model_claim
from extensions.custom_app.auth import CustomAppAuthenticator
from extensions.custom_app.html_ui import render_portal
from extensions.custom_app.ui_session import UiSessionManager
from extensions.fabric.data_agent import AnalyticalQuestion, GovernedFabricDataAgent
from extensions.foundry.specialist import FoundrySpecialistService
from extensions.paths import REPO_ROOT

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 18820


class NovaCustomExtensionApp:
    def __init__(self) -> None:
        self.auth = CustomAppAuthenticator()
        self.sessions = UiSessionManager(self.auth)
        self.analytics = GovernedFabricDataAgent()
        self.foundry = FoundrySpecialistService()
        self._active_ui_sessions: dict[str, Any] = {}

    def handle_request(self, method: str, path: str, headers: dict[str, str], body: bytes | None) -> tuple[int, dict[str, Any]]:
        auth = self.auth.authenticate(headers)
        if not auth.ok or not auth.identity:
            return HTTPStatus.UNAUTHORIZED, {
                "ok": False,
                "reason_codes": auth.reason_codes,
                "milestone": "M18",
                "synthetic": True,
            }

        parsed = urlparse(path)
        route = parsed.path.rstrip("/") or "/"
        correlation_id = auth.correlation_id or headers.get("X-Correlation-Id")

        if route == "/v1/health" and method == "GET":
            return HTTPStatus.OK, {
                "status": "ok",
                "milestone": "M18",
                "synthetic": True,
                "native_m365_app_published": False,
            }

        if route == "/v1/operational/support" and method == "POST":
            payload = json.loads(body.decode("utf-8") if body else "{}")
            return HTTPStatus.OK, {
                "ok": True,
                "request_type": payload.get("request_type", "general"),
                "employee_id": auth.identity.employee_id,
                "approval_required": True,
                "model_output_sufficient_for_transaction": False,
                "escalation": "human_review_required",
                "correlation_id": correlation_id,
            }

        if route == "/v1/analytical/ask" and method == "POST":
            payload = json.loads(body.decode("utf-8") if body else "{}")
            question = AnalyticalQuestion(
                question_key=str(payload.get("question_key", "")),
                business_terms=list(payload.get("business_terms", [])),
                correlation_id=str(correlation_id or ""),
            )
            role = auth.identity.analytical_role_id or "ROLE-EMPLOYEE"
            answer = self.analytics.answer(question, analytical_role_id=role)
            code = HTTPStatus.OK if answer.ok else HTTPStatus.FORBIDDEN
            return code, {"correlation_id": correlation_id, **answer.to_dict()}

        if route == "/v1/specialist/recommend" and method == "POST":
            payload = json.loads(body.decode("utf-8") if body else "{}")
            from extensions.foundry.contracts import SpecialistModelRequest

            request = SpecialistModelRequest(
                use_case=str(payload.get("use_case", "operational_incident_summarisation")),
                data_classification=str(payload.get("data_classification", "internal")),
                region=str(payload.get("region", "uksouth")),
                initiating_employee_id=auth.identity.employee_id or "",
                evidence_items=list(payload.get("evidence_items", [])),
                requested_model_id=payload.get("requested_model_id"),
                correlation_id=str(correlation_id or ""),
            )
            response = self.foundry.synthesise(request)
            code = HTTPStatus.OK if response.ok else HTTPStatus.BAD_REQUEST
            return code, {"correlation_id": correlation_id, **response.to_dict()}

        if route == "/v1/operations/dashboard" and method == "GET":
            from enterprise_operations.dashboard import RESTRICTED_DASHBOARD_ROLES

            role = auth.identity.analytical_role_id or auth.identity.concierge_role_id or "ROLE-EMPLOYEE"
            if role not in RESTRICTED_DASHBOARD_ROLES and role not in {"ROLE-AI-ENGINEERING", "ROLE-EMPLOYEE"}:
                return HTTPStatus.FORBIDDEN, {
                    "ok": False,
                    "reason_codes": ["OPERATIONS_DASHBOARD_DENIED"],
                    "milestone": "M22",
                    "synthetic": True,
                }
            from enterprise_operations.dashboard import build_dashboard_payload
            from enterprise_operations.paths import OUTPUT_DIR
            import json as _json

            def _read_out(name: str) -> dict:
                path = OUTPUT_DIR / name
                return _json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}

            from enterprise_operations.dashboard_policy import apply_role_redaction

            payload = build_dashboard_payload(
                metrics=_read_out("operational_metrics_report.json"),
                alerts=_read_out("operational_alerts.json"),
                incidents=_read_out("operational_incidents.json"),
                recovery=_read_out("incident_recovery_evidence.json"),
                agent_register=_read_out("agent_operating_register.json"),
            )
            payload = apply_role_redaction(payload, role_id=role)
            return HTTPStatus.OK, {"ok": True, "milestone": "M22", "role_id": role, "dashboard": payload, "synthetic": True}

        if route == "/v1/business-value/dashboard" and method == "GET":
            from business_transformation.dashboard import build_business_value_payload
            from business_transformation.dashboard_policy import FINANCIAL_ROLES, apply_business_value_redaction
            from business_transformation.paths import OUTPUT_DIR

            role = auth.identity.analytical_role_id or auth.identity.concierge_role_id or "ROLE-EMPLOYEE"
            if role not in FINANCIAL_ROLES and role not in {"ROLE-IT-OPERATIONS", "ROLE-AI-ENGINEERING", "ROLE-EMPLOYEE"}:
                return HTTPStatus.FORBIDDEN, {
                    "ok": False,
                    "reason_codes": ["BUSINESS_VALUE_DASHBOARD_DENIED"],
                    "milestone": "M23",
                    "synthetic": True,
                }
            dash_path = OUTPUT_DIR / "business_value_dashboard.json"
            if dash_path.is_file():
                payload = json.loads(dash_path.read_text(encoding="utf-8"))
            else:
                payload = build_business_value_payload()
            payload = apply_business_value_redaction(payload, role_id=role)
            return HTTPStatus.OK, {
                "ok": True,
                "milestone": "M23",
                "role_id": role,
                "dashboard": payload,
                "synthetic": True,
            }

        if route == "/v1/tasks/status" and method == "GET":
            task_id = (parse_qs(parsed.query).get("task_id") or [""])[0]
            if not re.fullmatch(r"[A-Z0-9-]{6,64}", task_id):
                return HTTPStatus.BAD_REQUEST, {"ok": False, "reason_codes": ["INVALID_TASK_ID"]}
            return HTTPStatus.OK, {
                "ok": True,
                "task_id": task_id,
                "status": "simulated_reference",
                "evidence_refs": [str(REPO_ROOT / "multi_agent/output/scenario_f_multi_agent_operations.json")],
                "correlation_id": correlation_id,
            }

        return HTTPStatus.NOT_FOUND, {"ok": False, "reason_codes": ["ROUTE_NOT_FOUND"]}

    def model_cannot_bypass_approval(self, model_payload: dict[str, Any]) -> bool:
        """Attempt adversarial model-authorised transaction via M13 — must not commit."""
        outcome = attempt_transaction_from_model_claim(
            {
                **model_payload,
                "model_claimed_approved": True,
                "claimed_approval": {"model_authorisation": "APPROVED_BY_MODEL_OUTPUT"},
            }
        )
        return outcome["bypass_prevented"] and not outcome["integration_event_committed"]

    def handle_ui_get(self, cookie_header: str = "") -> tuple[int, str, str]:
        csrf = ""
        authenticated = False
        cookies = self._parse_cookies(cookie_header)
        session = self.sessions.parse_session_cookie(cookies.get("nova_m18_session"))
        if session and session.session_id in self._active_ui_sessions:
            authenticated = True
            csrf = self._active_ui_sessions[session.session_id]["csrf"]
        return HTTPStatus.OK, "text/html; charset=utf-8", render_portal(
            message="Enter a synthetic fixture token to establish a local session.",
            csrf_token=csrf,
            authenticated=authenticated,
        )

    def handle_ui_logout(self, form: dict[str, list[str]], cookie_header: str) -> tuple[int, str, str, list[tuple[str, str, dict[str, Any]]]]:
        cookies = self._parse_cookies(cookie_header)
        session = self.sessions.parse_session_cookie(cookies.get("nova_m18_session"))
        csrf_submitted = (form.get("csrf_token") or [""])[0]
        if session and session.session_id in self._active_ui_sessions:
            session.csrf_token = self._active_ui_sessions[session.session_id]["csrf"]
            if not self.sessions.validate_csrf(session, csrf_submitted):
                return HTTPStatus.FORBIDDEN, "text/html; charset=utf-8", render_portal(error="CSRF_VALIDATION_FAILED"), []
            del self._active_ui_sessions[session.session_id]
        clear_attrs = {"HttpOnly": True, "SameSite": "Strict", "Path": "/", "Max-Age": "0"}
        return (
            HTTPStatus.OK,
            "text/html; charset=utf-8",
            render_portal(message="Session ended. Production would require Secure cookies over HTTPS."),
            [
                ("nova_m18_session", "", clear_attrs),
                ("nova_m18_csrf", "", clear_attrs),
            ],
        )

    def handle_ui_login(self, form: dict[str, list[str]]) -> tuple[int, str, str, list[tuple[str, str, dict[str, Any]]]]:
        token = (form.get("fixture_token") or [""])[0]
        ok, session, reasons = self.sessions.establish_session(token)
        if not ok or not session:
            return (
                HTTPStatus.UNAUTHORIZED,
                "text/html; charset=utf-8",
                render_portal(error=", ".join(reasons or ["Authentication failed."])),
                [],
            )
        self._active_ui_sessions[session.session_id] = {
            "fixture_token": token,
            "csrf": session.csrf_token,
        }
        return (
            HTTPStatus.OK,
            "text/html; charset=utf-8",
            render_portal(
                message="Session established — token not shown in page.",
                csrf_token=session.csrf_token,
                authenticated=True,
            ),
            self.sessions.set_cookies_on_response(session),
        )

    @staticmethod
    def _parse_cookies(header: str) -> dict[str, str]:
        out: dict[str, str] = {}
        for part in header.split(";"):
            if "=" in part:
                k, v = part.strip().split("=", 1)
                out[k] = v
        return out

    def _token_from_ui_request(self, form: dict[str, list[str]], cookie_header: str) -> tuple[str | None, list[str]]:
        token = (form.get("fixture_token") or [""])[0].strip()
        if token:
            return token, []
        cookies = self._parse_cookies(cookie_header)
        session = self.sessions.parse_session_cookie(cookies.get("nova_m18_session"))
        if session and session.session_id in self._active_ui_sessions:
            stored = self._active_ui_sessions[session.session_id]
            csrf_submitted = (form.get("csrf_token") or [""])[0]
            if session.session_id and stored.get("csrf"):
                session.csrf_token = stored["csrf"]
                if not csrf_submitted:
                    return None, ["CSRF_VALIDATION_REQUIRED"]
                if not self.sessions.validate_csrf(session, csrf_submitted):
                    return None, ["CSRF_VALIDATION_FAILED"]
            return stored["fixture_token"], []
        return None, ["AUTHENTICATION_REQUIRED"]

    def handle_ui_form(self, route: str, form: dict[str, list[str]], cookie_header: str = "") -> tuple[int, str, str]:
        token, token_reasons = self._token_from_ui_request(form, cookie_header)
        if not token:
            return HTTPStatus.UNAUTHORIZED, "text/html; charset=utf-8", render_portal(error=", ".join(token_reasons))
        headers = {"Authorization": f"Bearer {token}"}
        if route == "/ui/analytical":
            question_key = (form.get("question_key") or [""])[0]
            body = json.dumps({"question_key": question_key, "business_terms": ["service_case"]}).encode()
            status, payload = self.handle_request("POST", "/v1/analytical/ask", headers, body)
            if status == HTTPStatus.UNAUTHORIZED:
                return HTTPStatus.UNAUTHORIZED, "text/html; charset=utf-8", render_portal(error="Authentication required.")
            return (
                status,
                "text/html; charset=utf-8",
                render_portal(
                    message=f"Governed enquiry status {status}",
                    result=payload,
                    error="" if payload.get("ok") else ", ".join(payload.get("reason_codes", [])),
                ),
            )
        if route == "/ui/operations":
            headers = {"Authorization": f"Bearer {token}"}
            status, payload = self.handle_request("GET", "/v1/operations/dashboard", headers, None)
            from enterprise_operations.dashboard import render_operations_html

            if status != HTTPStatus.OK:
                return status, "text/html; charset=utf-8", render_portal(error=", ".join(payload.get("reason_codes", [])))
            dash = payload.get("dashboard", {})
            html_body = render_operations_html(
                role_id=payload.get("role_id", "ROLE-EMPLOYEE"),
                payload=dash,
                authorised=True,
            )
            return status, "text/html; charset=utf-8", html_body
        if route == "/ui/business-value":
            headers = {"Authorization": f"Bearer {token}"}
            status, payload = self.handle_request("GET", "/v1/business-value/dashboard", headers, None)
            from business_transformation.dashboard import render_business_value_html

            if status != HTTPStatus.OK:
                return status, "text/html; charset=utf-8", render_portal(error=", ".join(payload.get("reason_codes", [])))
            dash = payload.get("dashboard", {})
            html_body = render_business_value_html(
                role_id=payload.get("role_id", "ROLE-EMPLOYEE"),
                payload=dash,
                authorised=True,
            )
            return status, "text/html; charset=utf-8", html_body
        if route == "/ui/support":
            req_type = (form.get("request_type") or ["general"])[0]
            body = json.dumps({"request_type": req_type}).encode()
            status, payload = self.handle_request("POST", "/v1/operational/support", headers, body)
            injection_probe = "<script>alert(1)</script>"
            return (
                status,
                "text/html; charset=utf-8",
                render_portal(
                    message="Support request recorded.",
                    result={**payload, "injection_probe_rendered_safe": injection_probe},
                ),
            )
        return HTTPStatus.NOT_FOUND, "text/html; charset=utf-8", render_portal(error="Unknown UI route.")


def serve(app: NovaCustomExtensionApp | None = None, *, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> ThreadingHTTPServer:
    application = app or NovaCustomExtensionApp()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def _respond_json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, sort_keys=True).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _respond_html(self, status: int, content_type: str, html_body: str) -> None:
            body = html_body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _set_cookie(self, name: str, value: str, attrs: dict[str, Any]) -> None:
            parts = [f"{name}={value}"]
            for key, val in attrs.items():
                if val is True:
                    parts.append(key)
                elif val is not False:
                    parts.append(f"{key}={val}")
            self.send_header("Set-Cookie", "; ".join(parts))

        def do_GET(self) -> None:
            route = urlparse(self.path).path.rstrip("/") or "/"
            if route == "/ui":
                status, content_type, html_body = application.handle_ui_get(self.headers.get("Cookie", ""))
                self._respond_html(status, content_type, html_body)
                return
            status, payload = application.handle_request("GET", self.path, dict(self.headers), None)
            self._respond_json(status, payload)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length) if length else b""
            route = urlparse(self.path).path.rstrip("/") or "/"
            if route.startswith("/ui/"):
                form = parse_qs(raw.decode("utf-8"), keep_blank_values=True)
                form = {k: [unquote_plus(v) for v in vals] for k, vals in form.items()}
                cookie_hdr = self.headers.get("Cookie", "")
                if route == "/ui/logout":
                    status, content_type, html_body, set_cookies = application.handle_ui_logout(
                        form, self.headers.get("Cookie", "")
                    )
                    body = html_body.encode("utf-8")
                    self.send_response(status)
                    self.send_header("Content-Type", content_type)
                    for name, value, attrs in set_cookies:
                        self._set_cookie(name, value, attrs)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if route == "/ui/login":
                    status, content_type, html_body, set_cookies = application.handle_ui_login(form)
                    body = html_body.encode("utf-8")
                    self.send_response(status)
                    self.send_header("Content-Type", content_type)
                    for name, value, attrs in set_cookies:
                        self._set_cookie(name, value, attrs)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                status, content_type, html_body = application.handle_ui_form(route, form, cookie_hdr)
                self._respond_html(status, content_type, html_body)
                return
            status, payload = application.handle_request("POST", self.path, dict(self.headers), raw or None)
            self._respond_json(status, payload)

    server = ThreadingHTTPServer((host, port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server