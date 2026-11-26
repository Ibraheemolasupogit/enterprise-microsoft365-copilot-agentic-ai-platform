"""Input and output guardrails for tool and REST adapters."""

from __future__ import annotations

import json
from typing import Any

MAX_ARGUMENT_JSON_BYTES = 65_536
MAX_STRING_LENGTH = 4_096
FORBIDDEN_EXTERNAL_URL_KEYS = ("callback_url", "webhook_url", "redirect_url", "endpoint_url")


def validate_tool_input_schema(arguments: dict[str, Any] | None, input_schema: dict[str, Any] | None) -> tuple[bool, list[str]]:
    if not arguments or not input_schema:
        return True, []
    if input_schema.get("additionalProperties") is False:
        allowed = set((input_schema.get("properties") or {}).keys())
        extra = sorted(set(arguments.keys()) - allowed)
        if extra:
            return False, ["UNEXPECTED_FIELDS", *extra]
    return True, []


def validate_argument_payload(arguments: dict[str, Any] | None) -> tuple[bool, list[str]]:
    if arguments is None:
        return True, []
    try:
        encoded = json.dumps(arguments, separators=(",", ":"), ensure_ascii=True)
    except (TypeError, ValueError):
        return False, ["ARGUMENTS_NOT_JSON_SERIALISABLE"]
    if len(encoded.encode("utf-8")) > MAX_ARGUMENT_JSON_BYTES:
        return False, ["ARGUMENT_PAYLOAD_TOO_LARGE"]

    for key in FORBIDDEN_EXTERNAL_URL_KEYS:
        if key in arguments:
            return False, ["UNSAFE_EXTERNAL_ENDPOINT_KEY", key]

    def walk(value: Any, path: str) -> list[str]:
        errors: list[str] = []
        if isinstance(value, str) and len(value) > MAX_STRING_LENGTH:
            errors.append(f"STRING_TOO_LONG:{path}")
        elif isinstance(value, dict):
            for sub_key, sub_val in value.items():
                if sub_key not in arguments and path == "$":
                    continue
                errors.extend(walk(sub_val, f"{path}.{sub_key}"))
        elif isinstance(value, list):
            for idx, item in enumerate(value):
                errors.extend(walk(item, f"{path}[{idx}]"))
        return errors

    return (not walk(arguments, "$")), walk(arguments, "$")


def sanitise_error_detail(detail: str) -> str:
    lowered = detail.lower()
    if "traceback" in lowered or "sql" in lowered:
        return "Internal processing error"
    return detail[:256]