"""Production-oriented monolithic container entry — internal loopback for REST, MCP and A2A."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from extensions.custom_app.app import NovaCustomExtensionApp, serve
from extensions.custom_app.persistence import resolve_persistence
from extensions.custom_app.runtime_settings import load_runtime_settings, register_graceful_shutdown, shutdown_requested
from extensions.custom_app.telemetry import configure_logging, log_event


def _ensure_delegation_signing_key() -> None:
    if os.environ.get("NOVA_A2A_DELEGATION_SIGNING_KEY"):
        return
    script = REPO_ROOT / "scripts" / "provision_ephemeral_delegation_signing_key.py"
    if script.is_file():
        import subprocess

        out = subprocess.check_output(
            [sys.executable, str(script), "--shell-snippet"],
            text=True,
        ).strip()
        import re

        match = re.search(r"NOVA_A2A_SIGNING_MATERIAL='([^']+)'", out)
        if match:
            os.environ["NOVA_A2A_DELEGATION_SIGNING_KEY"] = match.group(1)
        elif out.startswith("export "):
            _, _, val = out.partition("=")
            os.environ["NOVA_A2A_DELEGATION_SIGNING_KEY"] = val.strip().strip("'").strip('"')
        elif out:
            os.environ["NOVA_A2A_DELEGATION_SIGNING_KEY"] = out


def _start_internal_rest() -> object | None:
    if os.environ.get("NOVA_SKIP_INTERNAL_REST") == "1":
        return None
    from integration.rest.app import NovaRestApplication, serve as rest_serve

    persistence = resolve_persistence()
    persistence.apply_env()
    settings = load_runtime_settings()
    app = NovaRestApplication()
    httpd = rest_serve(app=app, host=settings.integration_rest_host, port=settings.integration_rest_port)
    return httpd


def main() -> int:
    register_graceful_shutdown()
    logger = configure_logging()
    settings = load_runtime_settings()
    _ensure_delegation_signing_key()
    persistence = resolve_persistence()
    persistence.apply_env()

    os.environ.setdefault("NOVA_RUNTIME_MODE", settings.mode)
    os.environ.setdefault("NOVA_BIND_ALL", "1" if settings.mode == "cloud" else "0")

    rest_httpd = _start_internal_rest()
    log_event(
        logger,
        "internal_rest_started",
        host=settings.integration_rest_host,
        port=settings.integration_rest_port,
        enabled=rest_httpd is not None,
    )

    app = NovaCustomExtensionApp()
    httpd = serve(app)
    log_event(logger, "public_http_started", host=settings.bind_host, port=settings.port, build_id=settings.build_id)
    try:
        while not shutdown_requested():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        log_event(logger, "graceful_shutdown", phase="begin")
        httpd.shutdown()
        if rest_httpd is not None:
            rest_httpd.shutdown()
        log_event(logger, "graceful_shutdown", phase="complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())