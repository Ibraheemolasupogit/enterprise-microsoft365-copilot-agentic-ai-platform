"""HTTP response parsing helpers for M26/M27 container runtime assurance."""

from __future__ import annotations

import json
import re
import subprocess
from typing import Any

_BEARER_RE = re.compile(r"\bBearer\s+[A-Za-z0-9._-]+\b", re.IGNORECASE)
_CLIENT_SECRET_RE = re.compile(
    r"(client[_-]?secret|password|api[_-]?key|signing[_-]?key)\s*[:=]\s*['\"]?[^'\"\s,}]+",
    re.IGNORECASE,
)
_JWT_RE = re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")


def redact_diagnostic_body(raw: str, *, limit: int = 480) -> str:
    """Collapse whitespace and redact likely secrets before logging diagnostics."""
    collapsed = " ".join(raw.split())
    collapsed = _BEARER_RE.sub("Bearer [REDACTED]", collapsed)
    collapsed = _JWT_RE.sub("[REDACTED-JWT]", collapsed)
    collapsed = _CLIENT_SECRET_RE.sub(r"\1=[REDACTED]", collapsed)
    return collapsed[:limit]


def parse_curl_response_headers(header_text: str) -> dict[str, str]:
    """Parse curl -D output (may include status line and folded headers)."""
    headers: dict[str, str] = {}
    for block in header_text.split("\n\n"):
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        for line in lines[1:]:
            if ":" not in line:
                continue
            name, value = line.split(":", 1)
            headers[name.strip().lower()] = value.strip()
    return headers


def parse_json_object_response(
    *,
    status: int,
    raw_body: str,
    content_type: str,
    endpoint: str,
    method: str,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """
    Require a JSON object for assurance endpoints.

    Returns (payload or None, diagnostic dict).
    """
    text = raw_body.strip()
    meta: dict[str, Any] = {
        "endpoint": endpoint,
        "method": method,
        "http_status": status,
        "content_type": content_type or "unknown",
        "body_bytes": len(raw_body.encode("utf-8", errors="replace")),
    }
    if not text:
        meta["parse_error"] = "empty_body"
        meta["body_preview_redacted"] = ""
        return None, meta
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        meta["parse_error"] = "json_decode_error"
        meta["json_error"] = str(exc)
        meta["body_preview_redacted"] = redact_diagnostic_body(text)
        return None, meta
    if isinstance(payload, str):
        meta["parse_error"] = "json_string_not_object"
        meta["body_preview_redacted"] = redact_diagnostic_body(text)
        return None, meta
    if isinstance(payload, list):
        meta["parse_error"] = "json_array_not_object"
        meta["body_preview_redacted"] = redact_diagnostic_body(text)
        return None, meta
    if not isinstance(payload, dict):
        meta["parse_error"] = "json_scalar_not_object"
        meta["body_preview_redacted"] = redact_diagnostic_body(text)
        return None, meta
    return payload, meta


def curl_exchange(
    base_url: str,
    path: str,
    *,
    timeout: int = 90,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
) -> tuple[int, str, dict[str, str]]:
    """Issue an HTTP request via curl; returns status, body text, response headers (lower-case keys)."""
    cmd = [
        "curl",
        "-sS",
        "-w",
        "\nHTTP_STATUS:%{http_code}",
        "--max-time",
        str(timeout),
        "-X",
        method,
        "-D",
        "-",
    ]
    for key, value in (headers or {}).items():
        cmd.extend(["-H", f"{key}: {value}"])
    if body is not None:
        cmd.extend(["--data-binary", "@-"])
    cmd.append(f"{base_url}{path}")
    run_kwargs: dict[str, Any] = {"capture_output": True, "check": False}
    if body is not None:
        run_kwargs["input"] = body
    proc = subprocess.run(cmd, **run_kwargs)
    raw_out = (proc.stdout or b"").decode("utf-8", errors="replace")
    if proc.returncode != 0 and not raw_out:
        raise RuntimeError(f"curl_failed:{path}:{(proc.stderr or b'')[:200]!r}")
    marker = "\nHTTP_STATUS:"
    if marker not in raw_out:
        raise RuntimeError(f"curl_bad_status:{path}:{raw_out[-120:]}")
    prefixed, status_line = raw_out.rsplit(marker, 1)
    try:
        status = int(status_line.strip())
    except ValueError as exc:
        raise RuntimeError(f"curl_bad_status:{path}:{status_line!r}") from exc
    if "\r\n\r\n" in prefixed:
        header_blob, body_text = prefixed.split("\r\n\r\n", 1)
    elif "\n\n" in prefixed:
        header_blob, body_text = prefixed.split("\n\n", 1)
    else:
        header_blob, body_text = "", prefixed
    hdrs = parse_curl_response_headers(header_blob)
    return status, body_text, hdrs


DASHBOARD_DOCKERIGNORE_ALLOWLIST = (
    "enterprise_operations/output/operational_metrics_report.json",
    "enterprise_operations/output/operational_alerts.json",
    "enterprise_operations/output/operational_incidents.json",
    "enterprise_operations/output/incident_recovery_evidence.json",
    "enterprise_operations/output/agent_operating_register.json",
    "business_transformation/output/business_value_dashboard.json",
)


def assert_dashboard_dockerignore_policy(dockerignore_text: str) -> list[str]:
    """Return missing allowlist entries or blanket exclusions that block dashboard runtime."""
    problems: list[str] = []
    for line in dockerignore_text.splitlines():
        stripped = line.strip()
        if stripped == "business_transformation/**":
            problems.append("blanket business_transformation/** exclusion")
    for entry in DASHBOARD_DOCKERIGNORE_ALLOWLIST:
        needle = f"!{entry}"
        if needle not in dockerignore_text:
            problems.append(f"missing dockerignore exception {needle}")
    return problems