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
from extensions.fabric.data_agent import AnalyticalQuestion, GovernedFabricDataAgent
from extensions.foundry.specialist import FoundrySpecialistService
from extensions.paths import REPO_ROOT

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 18820


class NovaCustomExtensionApp:
    def __init__(self) -> None:
        self.auth = CustomAppAuthenticator()
        self.analytics = GovernedFabricDataAgent()
        self.foundry = FoundrySpecialistService()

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

    def handle_ui_get(self) -> tuple[int, str, str]:
        return HTTPStatus.OK, "text/html; charset=utf-8", render_portal(message="Enter a synthetic fixture token to continue.")

    def handle_ui_form(self, route: str, form: dict[str, list[str]]) -> tuple[int, str, str]:
        token = (form.get("fixture_token") or [""])[0]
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

        def do_GET(self) -> None:
            route = urlparse(self.path).path.rstrip("/") or "/"
            if route == "/ui":
                status, content_type, html_body = application.handle_ui_get()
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
                status, content_type, html_body = application.handle_ui_form(route, form)
                self._respond_html(status, content_type, html_body)
                return
            status, payload = application.handle_request("POST", self.path, dict(self.headers), raw or None)
            self._respond_json(status, payload)

    server = ThreadingHTTPServer((host, port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server