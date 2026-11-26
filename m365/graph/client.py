"""Reusable Graph client abstraction."""

from __future__ import annotations

import uuid
from typing import Literal

from m365.graph.audit import AuditLog
from m365.graph.auth import AuthenticationProvider, MockAuthenticationProvider
from m365.graph.contracts import GraphRequest, GraphResponse
from m365.graph.errors import GraphError, GraphErrorKind
from m365.graph.live_provider import LiveGraphProvider
from m365.graph.mock_provider import MockGraphProvider
from m365.graph.pagination import paginate
from m365.graph.retry import with_retries

ProviderMode = Literal["mock", "live"]


class GraphClient:
    def __init__(
        self,
        mode: ProviderMode = "mock",
        *,
        auth: AuthenticationProvider | None = None,
        audit: AuditLog | None = None,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.mode = mode
        self.auth = auth or MockAuthenticationProvider()
        self.audit = audit or AuditLog()
        self.timeout_seconds = timeout_seconds
        self._mock = MockGraphProvider()
        self._live = LiveGraphProvider()

    def request(self, graph_request: GraphRequest) -> GraphResponse:
        graph_request.correlation_id = graph_request.correlation_id or str(uuid.uuid4())

        def _call() -> GraphResponse:
            _ = self.auth.get_access_token()
            provider = self._mock if self.mode == "mock" else self._live
            return provider.invoke(graph_request)

        try:
            response = with_retries(_call)
            self.audit.record(
                correlation_id=graph_request.correlation_id,
                operation=graph_request.endpoint_key,
                provider=self.mode,
                status="success",
                detail={"method": graph_request.method},
            )
            return response
        except GraphError as exc:
            self.audit.record(
                correlation_id=graph_request.correlation_id,
                operation=graph_request.endpoint_key,
                provider=self.mode,
                status=exc.kind.value,
                detail={"message": exc.message},
            )
            raise

    def list_all_users(self) -> list[dict]:
        if self.mode != "mock":
            raise GraphError(GraphErrorKind.LIVE_PROVIDER_BLOCKED, "paginated mock inventory requires mock mode")

        def fetch(next_link: str | None):
            if next_link:
                return self._mock.fetch_page("users", next_link)
            response = self.request(GraphRequest(endpoint_key="users"))
            return response.data  # type: ignore[return-value]

        return paginate(fetch)