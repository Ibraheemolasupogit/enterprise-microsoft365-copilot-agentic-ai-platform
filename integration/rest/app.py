"""Loopback REST API for enterprise operations — versioned routes over shared facade."""

from __future__ import annotations

import json
import re
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from integration.authorization.transport import TransportAuthenticator
from integration.rest.errors import error_body
from integration.security.limits import validate_argument_payload
from integration.approval.human_approval_service import HumanApprovalService
from integration.services.enterprise_operations import EnterpriseOperationsService
from integration.services.runtime_context import build_enterprise_operations

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 18765


class NovaRestApplication:
    def __init__(self, operations: EnterpriseOperationsService | None = None) -> None:
        self.operations = operations or build_enterprise_operations()
        self.authenticator = TransportAuthenticator()
        self.human_approval = HumanApprovalService(self.operations._authz)

    def handle_request(self, method: str, path: str, headers: dict[str, str], body: bytes | None) -> tuple[int, dict[str, Any]]:
        parsed = urlparse(path)
        correlation_id = headers.get("X-Correlation-Id")
        auth = self.authenticator.authenticate_headers(headers)
        if not auth.ok or not auth.identity:
            return HTTPStatus.UNAUTHORIZED, error_body("AUTHENTICATION_REQUIRED", "Bearer fixture token required", auth.correlation_id)

        correlation_id = auth.correlation_id or correlation_id
        route = parsed.path.rstrip("/") or "/"

        if route == "/v1/health" and method == "GET":
            return HTTPStatus.OK, {"status": "ok", "synthetic": True, "milestone": "M16"}

        if route == "/v1/ready" and method == "GET":
            return HTTPStatus.OK, {"ready": True, "stores": "local_sqlite"}

        if route.startswith("/v1/devices/") and route.endswith("/compliance") and method == "GET":
            device_id = route.removeprefix("/v1/devices/").removesuffix("/compliance")
            result = self.operations.invoke_tool(
                mcp_tool_name="nova_device_compliance_v1",
                arguments={"device_id": device_id},
                identity=auth.identity,
                transport="rest",
                correlation_id=correlation_id,
            )
            status = HTTPStatus.OK if result.status == "success" else HTTPStatus.FORBIDDEN
            return status, {"correlation_id": correlation_id, **result.to_dict()}

        match_case = re.fullmatch(r"/v1/service-cases/([^/]+)", route)
        if match_case and method == "GET":
            case_id = match_case.group(1)
            result = self.operations.invoke_tool(
                mcp_tool_name="nova_dynamics_service_case_v1",
                arguments={"case_id": case_id},
                identity=auth.identity,
                transport="rest",
                correlation_id=correlation_id,
            )
            code = HTTPStatus.OK if result.status in {"success", "denied"} else HTTPStatus.BAD_REQUEST
            return code, {"correlation_id": correlation_id, **result.to_dict()}

        match_inv = re.fullmatch(r"/v1/inventory/([^/]+)/availability", route)
        if match_inv and method == "GET":
            item_id = match_inv.group(1)
            result = self.operations.invoke_tool(
                mcp_tool_name="nova_inventory_availability_v1",
                arguments={"item_id": item_id},
                identity=auth.identity,
                transport="rest",
                correlation_id=correlation_id,
            )
            return HTTPStatus.OK, {"correlation_id": correlation_id, **result.to_dict()}

        match_partner = re.fullmatch(r"/v1/partners/([^/]+)/service-status", route)
        if match_partner and method == "GET":
            partner_id = match_partner.group(1)
            query = parse_qs(parsed.query)
            external_case_id = (query.get("external_case_id") or [""])[0]
            result = self.operations.invoke_tool(
                mcp_tool_name="nova_salesforce_partner_service_v1",
                arguments={"partner_account_id": partner_id, "external_case_id": external_case_id},
                identity=auth.identity,
                transport="rest",
                correlation_id=correlation_id,
            )
            code = HTTPStatus.FORBIDDEN if result.status == "denied" else HTTPStatus.OK
            return code, {"correlation_id": correlation_id, **result.to_dict()}

        if route == "/v1/service-requests/prepare" and method == "POST":
            payload = json.loads(body.decode("utf-8") if body else "{}")
            ok, errors = validate_argument_payload(payload)
            if not ok:
                return HTTPStatus.BAD_REQUEST, error_body("VALIDATION_FAILED", ",".join(errors), correlation_id)
            if payload.get("requester_employee_id") and payload["requester_employee_id"] != auth.identity.employee_id:
                return HTTPStatus.FORBIDDEN, error_body("CALLER_IDENTITY_MISMATCH", "Body employee mismatch", correlation_id)
            result = self.operations.invoke_tool(
                mcp_tool_name="nova_service_request_prepare_v1",
                arguments={k: v for k, v in payload.items() if k != "requester_employee_id"},
                identity=auth.identity,
                transport="rest",
                correlation_id=correlation_id,
            )
            return HTTPStatus.OK, {"correlation_id": correlation_id, **result.to_dict()}

        match_approval = re.fullmatch(r"/v1/approvals/([^/]+)/decide", route)
        if match_approval and method == "POST":
            approval_id = match_approval.group(1)
            payload = json.loads(body.decode("utf-8") if body else "{}")
            if payload.get("decision") != "approve":
                return HTTPStatus.BAD_REQUEST, error_body("INVALID_DECISION", "Only approve supported locally", correlation_id)
            fingerprint = str(payload.get("expected_fingerprint", ""))
            if not fingerprint:
                return HTTPStatus.BAD_REQUEST, error_body("FINGERPRINT_REQUIRED", "Parameter binding required", correlation_id)
            decision = self.human_approval.approve(
                approval_id=approval_id,
                expected_fingerprint=fingerprint,
                identity=auth.identity,
            )
            code = HTTPStatus.OK if decision.status == "approved" else HTTPStatus.FORBIDDEN
            return code, {"correlation_id": correlation_id, **decision.to_dict(), "approval_id": approval_id}

        if route == "/v1/actions/execute" and method == "POST":
            payload = json.loads(body.decode("utf-8") if body else "{}")
            idem = headers.get("Idempotency-Key")
            if idem:
                payload.setdefault("parameters", {})
                payload["parameters"]["idempotency_key"] = idem
            result = self.operations.invoke_tool(
                mcp_tool_name="nova_approved_action_execute_v1",
                arguments={
                    "target_tool": payload.get("target_tool", "nova_service_request_prepare_v1"),
                    "parameters": payload.get("parameters", {}),
                    "approval_id": payload.get("approval_id", ""),
                },
                identity=auth.identity,
                transport="rest",
                correlation_id=correlation_id,
            )
            code = HTTPStatus.FORBIDDEN if result.status == "denied" else HTTPStatus.OK
            return code, {"correlation_id": correlation_id, **result.to_dict()}

        return HTTPStatus.NOT_FOUND, error_body("NOT_FOUND", f"Unknown route {route}", correlation_id)


def make_handler(app: NovaRestApplication) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def _headers_dict(self) -> dict[str, str]:
            return {k: v for k, v in self.headers.items()}

        def _send(self, code: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, sort_keys=True).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            code, payload = app.handle_request("GET", self.path, self._headers_dict(), None)
            self._send(code, payload)

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length else b""
            code, payload = app.handle_request("POST", self.path, self._headers_dict(), raw)
            self._send(code, payload)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
            return

    return Handler


def serve(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, app: NovaRestApplication | None = None) -> ThreadingHTTPServer:
    application = app or NovaRestApplication()
    httpd = ThreadingHTTPServer((host, port), make_handler(application))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd