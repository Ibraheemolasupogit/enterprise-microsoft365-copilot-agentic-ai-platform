"""Optional live Graph provider — disabled by default."""

from __future__ import annotations

import os

from m365.graph.auth import LiveAuthenticationProvider
from m365.graph.contracts import GraphRequest, GraphResponse
from m365.graph.errors import GraphError, GraphErrorKind
from m365.graph.mock_provider import MockGraphProvider, SYNTHETIC_MARKERS


class LiveGraphProvider:
    LIVE_ENV = "NOVA_M365_LIVE_ENABLED"

    def __init__(self) -> None:
        self._auth = LiveAuthenticationProvider()
        self._enabled = os.environ.get(self.LIVE_ENV, "").lower() in {"1", "true", "yes"}

    def invoke(self, request: GraphRequest) -> GraphResponse:
        if not self._enabled:
            raise GraphError(
                GraphErrorKind.LIVE_PROVIDER_BLOCKED,
                f"Live Graph disabled. Set {self.LIVE_ENV} only with IG approval.",
            )
        for value in request.path_params.values():
            MockGraphProvider.assert_no_live_synthetic_identity(value)
        if request.body:
            body_str = str(request.body)
            for marker in SYNTHETIC_MARKERS:
                if marker.lower() in body_str.lower():
                    raise GraphError(GraphErrorKind.LIVE_PROVIDER_BLOCKED, "synthetic body blocked for live")
        raise NotImplementedError(
            "Live Graph HTTP calls are out of scope for M5. Use mock provider."
        )