"""Lightweight local web interface for governed agent ecosystem access."""

from __future__ import annotations

import json
import re
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse, unquote_plus

from extensions.custom_app.agent_bridge import AgentWorkspaceBridge
from extensions.custom_app.approval_guard import attempt_transaction_from_model_claim
from extensions.custom_app.approval_workspace import ApprovalWorkspace
from extensions.custom_app.cloud_auth import RuntimeAuthenticator
from extensions.custom_app.enterprise_ui import render_enterprise_shell
from extensions.custom_app.html_ui import render_portal
from extensions.custom_app.persistence import resolve_persistence
from extensions.custom_app.runtime_settings import load_runtime_settings, shutdown_requested
from extensions.custom_app.telemetry import configure_logging, log_event
from extensions.custom_app.ui_session import UiSessionManager
from extensions.fabric.data_agent import AnalyticalQuestion, GovernedFabricDataAgent
from extensions.foundry.specialist import FoundrySpecialistService
from extensions.paths import REPO_ROOT

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 18820


class NovaCustomExtensionApp:
    def __init__(self) -> None:
        self.settings = load_runtime_settings()
        self.persistence = resolve_persistence()
        self.persistence.apply_env()
        self.auth = RuntimeAuthenticator(runtime_mode=self.settings.mode)
        self.sessions = UiSessionManager(self.auth._fixture_auth)
        self.analytics = GovernedFabricDataAgent()
        self.foundry = FoundrySpecialistService()
        self.agent_bridge = AgentWorkspaceBridge()
        self.agent_bridge.configure_multi_agent(self.persistence.orchestration_db)
        self.approval_workspace = ApprovalWorkspace(self.auth)
        self.logger = configure_logging()
        self._ready = True
        self._active_ui_sessions: dict[str, Any] = {}
        log_event(
            self.logger,
            "nova_custom_app_initialised",
            mode=self.settings.mode,
            bind=f"{self.settings.bind_host}:{self.settings.port}",
        )

    def handle_request(self, method: str, path: str, headers: dict[str, str], body: bytes | None) -> tuple[int, dict[str, Any]]:
        parsed = urlparse(path)
        route = parsed.path.rstrip("/") or "/"

        if route in {"/healthz", "/v1/livez"} and method == "GET":
            return HTTPStatus.OK, {
                "status": "alive",
                "milestone": "M26",
                "synthetic": True,
                "shutdown_requested": shutdown_requested(),
            }

        if route in {"/readyz", "/v1/ready"} and method == "GET":
            code = HTTPStatus.OK if self._ready else HTTPStatus.SERVICE_UNAVAILABLE
            return code, {
                "ready": self._ready,
                "milestone": "M26",
                "synthetic": True,
                "runtime_mode": self.settings.mode,
                "persistence_ephemeral": self.persistence.ephemeral,
            }

        if route == "/v1/version" and method == "GET":
            return HTTPStatus.OK, {
                "build_id": self.settings.build_id,
                "milestone": "M26",
                "synthetic": True,
            }

        if route == "/v1/health" and method == "GET":
            return HTTPStatus.OK, {
                "status": "ok",
                "milestone": "M26",
                "synthetic": True,
                "native_m365_app_published": False,
                "runtime_mode": self.settings.mode,
                "environment": self.settings.environment_label,
            }

        auth = self.auth.authenticate(headers)
        if not auth.ok or not auth.identity:
            return HTTPStatus.UNAUTHORIZED, {
                "ok": False,
                "reason_codes": auth.reason_codes,
                "milestone": "M26",
                "synthetic": True,
            }

        correlation_id = auth.correlation_id or headers.get("X-Correlation-Id")

        if route == "/v1/agent/chat" and method == "POST":
            payload = json.loads(body.decode("utf-8") if body else "{}")
            message = str(payload.get("message", "")).strip()
            if not message:
                return HTTPStatus.BAD_REQUEST, {"ok": False, "reason_codes": ["MESSAGE_REQUIRED"]}
            result = self.agent_bridge.handle_agent_message(
                message=message,
                identity=auth.identity,
                correlation_id=correlation_id,
            )
            log_event(self.logger, "agent_chat_completed", correlation_id=correlation_id, ok=result.get("ok"))
            return HTTPStatus.OK, result

        if route == "/v1/approvals/pending" and method == "GET":
            return HTTPStatus.OK, self.approval_workspace.list_pending(auth.identity)

        match_apr = re.fullmatch(r"/v1/approvals/([^/]+)/decide", route)
        if match_apr and method == "POST":
            approval_id = match_apr.group(1)
            payload = json.loads(body.decode("utf-8") if body else "{}")
            outcome = self.approval_workspace.decide(
                approval_id=approval_id,
                decision=str(payload.get("decision", "")),
                identity=auth.identity,
                fingerprint=payload.get("fingerprint"),
            )
            code = HTTPStatus.OK if outcome.get("ok") else HTTPStatus.FORBIDDEN
            return code, outcome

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

    def _session_context(self, cookie_header: str) -> tuple[bool, str, str | None, str | None, str | None]:
        cookies = self._parse_cookies(cookie_header)
        session = self.sessions.parse_session_cookie(cookies.get("nova_m18_session"))
        if not session or session.session_id not in self._active_ui_sessions:
            return False, "", None, None, None
        stored = self._active_ui_sessions[session.session_id]
        token = stored.get("fixture_token", "")
        auth = self.auth.authenticate_fixture_for_local_ui({"Authorization": f"Bearer {token}"})
        if not auth.ok or not auth.identity:
            return False, stored.get("csrf", ""), None, None, None
        return (
            True,
            stored.get("csrf", ""),
            auth.identity.employee_id,
            auth.identity.concierge_role_id,
            token,
        )

    def _render_shell(
        self,
        *,
        section: str,
        cookie_header: str,
        message: str = "",
        error: str = "",
        chat_reply: str = "",
        trace_rows: list[dict[str, str]] | None = None,
        extra_result: dict[str, Any] | None = None,
    ) -> str:
        authenticated, csrf, employee_id, role_id, token = self._session_context(cookie_header)
        approvals = []
        health = None
        if section == "overview":
            _, health_payload = self.handle_request("GET", "/v1/health", {}, None)
            health = health_payload
        if section == "approvals" and authenticated and token:
            _, pending = self.handle_request("GET", "/v1/approvals/pending", {"Authorization": f"Bearer {token}"}, None)
            approvals = pending.get("pending", [])
        return render_enterprise_shell(
            environment_label=self.settings.environment_label,
            runtime_mode=self.settings.mode,
            authenticated=authenticated,
            employee_id=employee_id,
            role_id=role_id,
            csrf_token=csrf,
            active_section=section,
            message=message,
            error=error,
            chat_reply=chat_reply,
            trace_rows=trace_rows,
            approvals=approvals,
            health=health,
            extra_result=extra_result,
        )

    def handle_ui_get(self, cookie_header: str = "", section: str = "overview") -> tuple[int, str, str]:
        if section not in {"overview", "agent", "approvals", "operations", "business"}:
            section = "overview"
        msg = "Enterprise agent workspace — synthetic demonstration data only."
        if self.settings.is_cloud:
            msg = "Cloud mode: authenticate via Entra at platform ingress before using agent APIs."
        return HTTPStatus.OK, "text/html; charset=utf-8", self._render_shell(section=section, cookie_header=cookie_header, message=msg)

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
        if self.settings.is_cloud:
            return (
                HTTPStatus.FORBIDDEN,
                "text/html; charset=utf-8",
                self._render_shell(section="overview", cookie_header="", error="Fixture login disabled in cloud mode."),
                [],
            )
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
        html_body = render_enterprise_shell(
            environment_label=self.settings.environment_label,
            runtime_mode=self.settings.mode,
            authenticated=True,
            employee_id=session.employee_id,
            role_id=None,
            csrf_token=session.csrf_token,
            active_section="agent",
            message="Session established — token not shown in page.",
        )
        return (
            HTTPStatus.OK,
            "text/html; charset=utf-8",
            html_body,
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
        if route == "/ui/agent":
            message = (form.get("message") or [""])[0].strip()
            body = json.dumps({"message": message}).encode()
            status, payload = self.handle_request("POST", "/v1/agent/chat", headers, body)
            trace = self.agent_bridge.serialise_trace_for_ui(payload)
            return (
                status,
                "text/html; charset=utf-8",
                self._render_shell(
                    section="agent",
                    cookie_header=cookie_header,
                    chat_reply=str(payload.get("reply", "")),
                    trace_rows=trace,
                    error="" if payload.get("ok") else ", ".join(payload.get("reason_codes", [])),
                ),
            )
        if route == "/ui/approval-decide":
            approval_id = (form.get("approval_id") or [""])[0]
            fingerprint = (form.get("fingerprint") or [""])[0]
            decision = (form.get("decision") or [""])[0]
            body = json.dumps({"decision": decision, "fingerprint": fingerprint}).encode()
            status, payload = self.handle_request("POST", f"/v1/approvals/{approval_id}/decide", headers, body)
            return (
                status,
                "text/html; charset=utf-8",
                self._render_shell(
                    section="approvals",
                    cookie_header=cookie_header,
                    extra_result=payload,
                    error="" if payload.get("ok") else ", ".join(payload.get("reason_codes", [])),
                ),
            )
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


def serve(app: NovaCustomExtensionApp | None = None, *, host: str | None = None, port: int | None = None) -> ThreadingHTTPServer:
    application = app or NovaCustomExtensionApp()
    bind_host = host or application.settings.bind_host or DEFAULT_HOST
    bind_port = port or application.settings.port or DEFAULT_PORT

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
            parsed = urlparse(self.path)
            route = parsed.path.rstrip("/") or "/"
            if route == "/ui":
                section = (parse_qs(parsed.query).get("section") or ["overview"])[0]
                status, content_type, html_body = application.handle_ui_get(self.headers.get("Cookie", ""), section=section)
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

    server = ThreadingHTTPServer((bind_host, bind_port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server