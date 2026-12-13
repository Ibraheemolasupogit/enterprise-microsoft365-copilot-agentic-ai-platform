"""Redact deployment secrets from command plans and captured process output."""

from __future__ import annotations

import os
import re
from typing import Iterable


SENSITIVE_ENV_KEYS = (
    "NOVA_ENTRA_CLIENT_SECRET",
    "NOVA_A2A_DELEGATION_SIGNING_KEY",
    "NOVA_A2A_SIGNING_MATERIAL",
)

SENSITIVE_PARAM_KEYS = frozenset(
    {
        "entraClientSecret",
        "delegationSigningKey",
    }
)

REDACTED_PLACEHOLDER = "***REDACTED***"


def collect_sentinel_secrets(extra: Iterable[str] | None = None) -> list[str]:
    values: list[str] = []
    for key in SENSITIVE_ENV_KEYS:
        val = os.environ.get(key, "")
        if val:
            values.append(val)
    if extra:
        for item in extra:
            if item and item not in values:
                values.append(item)
    return values


def redact_text(text: str, secrets: Iterable[str]) -> str:
    redacted = text
    for secret in secrets:
        if not secret or len(secret) < 4:
            continue
        redacted = redacted.replace(secret, REDACTED_PLACEHOLDER)
    return redacted


def redact_argv(argv: list[str], secrets: Iterable[str] | None = None) -> list[str]:
    secret_list = list(secrets or collect_sentinel_secrets())
    out: list[str] = []
    i = 0
    while i < len(argv):
        token = argv[i]
        if token.startswith("{"):
            try:
                import json

                payload = json.loads(token)
                if isinstance(payload, dict):
                    out.append(_redact_json_params(payload))
                    i += 1
                    continue
            except json.JSONDecodeError:
                pass
        if "=" in token and not token.startswith("--"):
            key, _, value = token.partition("=")
            if key in ("entraClientSecret", "delegationSigningKey"):
                out.append(f"{key}={REDACTED_PLACEHOLDER}")
                i += 1
                continue
            out.append(f"{key}={redact_text(value, secret_list)}")
            i += 1
            continue
        out.append(redact_text(token, secret_list))
        i += 1
    return out


def _redact_json_params(payload: dict) -> str:
    import json

    sanitized: dict = {}
    for key, val in payload.items():
        if isinstance(val, dict) and "value" in val:
            inner = val["value"]
            if key in SENSITIVE_PARAM_KEYS:
                sanitized[key] = {"value": REDACTED_PLACEHOLDER}
            elif isinstance(inner, str):
                sanitized[key] = {"value": REDACTED_PLACEHOLDER if key in SENSITIVE_PARAM_KEYS else inner}
            else:
                sanitized[key] = val
        elif key in SENSITIVE_PARAM_KEYS:
            sanitized[key] = REDACTED_PLACEHOLDER
        else:
            sanitized[key] = val
    return json.dumps(sanitized, separators=(",", ":"))