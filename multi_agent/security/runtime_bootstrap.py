"""Runtime-only synthetic credentials for local A2A execution."""

from __future__ import annotations

import os
import uuid


def ensure_delegation_signing_key() -> str:
    """
    Supplies an ephemeral synthetic signing key when the environment variable is unset.

    This is not production Entra material and is never embedded in delegation messages.
    """
    existing = os.environ.get("NOVA_A2A_DELEGATION_SIGNING_KEY", "").strip()
    if existing:
        return existing
    key = f"SYNTHETIC-EPHEMERAL-{uuid.uuid4().hex}"
    os.environ["NOVA_A2A_DELEGATION_SIGNING_KEY"] = key
    return key