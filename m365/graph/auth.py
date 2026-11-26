"""Authentication interface for Graph providers."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class AuthContext:
    mode: str
    tenant_id: str | None = None
    principal: str | None = None


class AuthenticationProvider(ABC):
    @abstractmethod
    def get_access_token(self) -> str:
        ...

    @abstractmethod
    def context(self) -> AuthContext:
        ...


class MockAuthenticationProvider(AuthenticationProvider):
    def get_access_token(self) -> str:
        return "mock-access-token-synthetic"

    def context(self) -> AuthContext:
        return AuthContext(
            mode="mock",
            tenant_id="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
            principal="synthetic@m365-admin.local",
        )


class LiveAuthenticationProvider(AuthenticationProvider):
    """Live auth is disabled unless explicitly enabled. Never use with synthetic IDs."""

    LIVE_ENV = "NOVA_M365_LIVE_ENABLED"

    def __init__(self) -> None:
        self._enabled = os.environ.get(self.LIVE_ENV, "").lower() in {"1", "true", "yes"}

    def get_access_token(self) -> str:
        if not self._enabled:
            raise PermissionError(
                f"Live Graph provider disabled. Set {self.LIVE_ENV}=true only after IG approval."
            )
        raise NotImplementedError("Live token acquisition not implemented in M5 portfolio")

    def context(self) -> AuthContext:
        return AuthContext(mode="live", tenant_id=None, principal=None)