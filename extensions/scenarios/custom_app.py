"""Custom application scenario — authorised and unauthorised access."""

from __future__ import annotations

import json
import socket
from typing import Any
from urllib import error, request

from extensions.custom_app.app import NovaCustomExtensionApp, serve

EXEC_TOKEN = "FIXTURE-TOKEN-EXEC-00005"
EMPLOYEE_TOKEN = "FIXTURE-TOKEN-EMPLOYEE-00007"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _post(port: int, path: str, token: str, body: dict) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8")
    req = request.Request(
        f"http://127.0.0.1:{port}{path}",
        data=data,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        return exc.code, json.loads(raw) if raw else {}


class CustomApplicationScenario:
    SCENARIO_KEY = "SCEN-CUSTOM-APP-GOVERNED-ACCESS"

    def run(self) -> dict[str, Any]:
        port = _free_port()
        server = serve(NovaCustomExtensionApp(), port=port)
        try:
            ok_status, ok_body = _post(
                port,
                "/v1/analytical/ask",
                EXEC_TOKEN,
                {
                    "question_key": "copilot_rollout_evidence",
                    "business_terms": ["service_case"],
                },
            )
            deny_status, deny_body = _post(
                port,
                "/v1/analytical/ask",
                EMPLOYEE_TOKEN,
                {
                    "question_key": "security_incident_trend",
                    "business_terms": ["service_case"],
                },
            )
            passed = ok_status == 200 and ok_body.get("ok") is True and deny_status == 403
            return {
                "scenario_key": self.SCENARIO_KEY,
                "passed": passed,
                "authorised_request": {"status": ok_status, "body": ok_body},
                "unauthorised_request": {"status": deny_status, "body": deny_body},
                "synthetic": True,
                "native_m365_app_published": False,
            }
        finally:
            server.shutdown()