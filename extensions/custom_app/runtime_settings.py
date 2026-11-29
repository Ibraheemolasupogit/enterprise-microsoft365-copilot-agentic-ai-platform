"""Runtime configuration for local development and cloud container deployment."""

from __future__ import annotations

import os
import signal
from dataclasses import dataclass
from pathlib import Path

from extensions.paths import REPO_ROOT


@dataclass(frozen=True)
class RuntimeSettings:
    mode: str
    bind_host: str
    port: int
    data_dir: Path
    tmp_dir: Path
    integration_rest_host: str
    integration_rest_port: int
    a2a_enabled: bool
    build_id: str
    graceful_shutdown_requested: bool = False

    @property
    def is_cloud(self) -> bool:
        return self.mode == "cloud"

    @property
    def is_local(self) -> bool:
        return self.mode == "local"

    @property
    def environment_label(self) -> str:
        return "Azure Container Apps (cloud)" if self.is_cloud else "Local development"


def _runtime_mode() -> str:
    raw = (os.environ.get("NOVA_RUNTIME_MODE") or "local").strip().lower()
    return raw if raw in {"local", "cloud"} else "local"


def load_runtime_settings() -> RuntimeSettings:
    mode = _runtime_mode()
    port = int(os.environ.get("PORT") or os.environ.get("NOVA_HTTP_PORT") or "8080")
    bind = "0.0.0.0" if mode == "cloud" or os.environ.get("NOVA_BIND_ALL") == "1" else "127.0.0.1"
    data_root = Path(os.environ.get("NOVA_DATA_DIR") or (REPO_ROOT / "container" / "runtime-data"))
    tmp_root = Path(os.environ.get("NOVA_TMP_DIR") or (data_root / "tmp"))
    data_root.mkdir(parents=True, exist_ok=True)
    tmp_root.mkdir(parents=True, exist_ok=True)
    return RuntimeSettings(
        mode=mode,
        bind_host=bind,
        port=port,
        data_dir=data_root,
        tmp_dir=tmp_root,
        integration_rest_host=os.environ.get("NOVA_INTEGRATION_REST_HOST") or "127.0.0.1",
        integration_rest_port=int(os.environ.get("NOVA_INTEGRATION_REST_PORT") or "18765"),
        a2a_enabled=os.environ.get("NOVA_A2A_ENABLED", "1") != "0",
        build_id=os.environ.get("NOVA_BUILD_ID") or "dev-unversioned",
    )


_SHUTDOWN = {"requested": False}


def register_graceful_shutdown() -> None:
    def _handler(signum: int, frame: object) -> None:
        _SHUTDOWN["requested"] = True

    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(sig, _handler)
        except (ValueError, OSError):
            pass


def shutdown_requested() -> bool:
    return _SHUTDOWN["requested"]