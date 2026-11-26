"""Synthetic fixture key resolution — tokens stay out of signed payloads."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from multi_agent.paths import DATA_DIR


@lru_cache
def _load() -> dict[str, Any]:
    return json.loads((DATA_DIR / "auth_fixtures.json").read_text(encoding="utf-8"))


def fixture_rows() -> list[dict[str, Any]]:
    return list(_load()["identities"])


def token_to_fixture_key(fixture_token: str) -> str | None:
    for row in fixture_rows():
        if row.get("fixture_token") == fixture_token:
            key = row.get("fixture_key")
            if key:
                return str(key)
    return None


def fixture_key_to_token(fixture_key: str) -> str | None:
    for row in fixture_rows():
        if row.get("fixture_key") == fixture_key:
            token = row.get("fixture_token")
            if token:
                return str(token)
    return None


def allowed_task_access_signing_keys() -> frozenset[str]:
    policies = json.loads((DATA_DIR / "delegation_policies.json").read_text(encoding="utf-8"))
    return frozenset(policies.get("task_access_signing_fixture_keys", ["COORDINATOR_OPS"]))