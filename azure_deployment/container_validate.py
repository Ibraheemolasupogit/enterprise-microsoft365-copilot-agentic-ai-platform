"""Container build and local runtime checks for M26 (no cloud push)."""

from __future__ import annotations

import json
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from extensions.paths import REPO_ROOT

DOCKERFILE = REPO_ROOT / "Dockerfile"


def _docker_available() -> bool:
    return shutil.which("docker") is not None


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def validate_container_offline() -> dict[str, Any]:
    payload: dict[str, Any] = {
        "milestone": "M26",
        "synthetic": True,
        "dockerfile_present": DOCKERFILE.is_file(),
        "docker_available": _docker_available(),
        "image_build_attempted": False,
        "image_build_succeeded": False,
        "local_smoke_executed": False,
        "local_smoke_passed": False,
        "target_platform": "linux/amd64",
        "note": "ARM-only local images are insufficient proof for Azure amd64 runtime.",
    }
    if not payload["dockerfile_present"]:
        payload["failures"] = ["DOCKERFILE_MISSING"]
        return payload
    if not payload["docker_available"]:
        payload["failures"] = ["DOCKER_UNAVAILABLE"]
        return payload

    image_tag = "nova-agent-workload:m26-local"
    build_cmd = [
        "docker",
        "buildx",
        "build",
        "--platform",
        "linux/amd64",
        "-t",
        image_tag,
        str(REPO_ROOT),
    ]
    payload["image_build_attempted"] = True
    proc = subprocess.run(build_cmd, capture_output=True, text=True, check=False)
    payload["image_build_exit_code"] = proc.returncode
    payload["image_build_succeeded"] = proc.returncode == 0
    if proc.returncode != 0:
        payload["stderr_tail"] = proc.stderr.strip()[-800:]
        payload["failures"] = ["IMAGE_BUILD_FAILED"]
        return payload

    host_port = _free_port()
    run_cmd = [
        "docker",
        "run",
        "--rm",
        "-d",
        "-p",
        f"127.0.0.1:{host_port}:8080",
        "-e",
        "NOVA_RUNTIME_MODE=cloud",
        "-e",
        "NOVA_CLOUD_AUTH_TEST_PRINCIPAL=",
        image_tag,
    ]
    payload["local_smoke_executed"] = True
    run_proc = subprocess.run(run_cmd, capture_output=True, text=True, check=False)
    if run_proc.returncode != 0:
        payload["failures"] = ["CONTAINER_START_FAILED"]
        payload["stderr_tail"] = run_proc.stderr.strip()[-500:]
        return payload
    container_id = run_proc.stdout.strip()

    def _stop() -> None:
        subprocess.run(["docker", "stop", container_id], capture_output=True, check=False)

    try:
        deadline = time.time() + 45
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{host_port}/healthz", timeout=2) as resp:
                    payload["health_status"] = json.loads(resp.read().decode("utf-8"))
                    payload["local_smoke_passed"] = resp.status == 200
                    break
            except (urllib.error.URLError, TimeoutError):
                time.sleep(1)
        else:
            payload["failures"] = ["HEALTHZ_TIMEOUT"]
    finally:
        _stop()
    return payload


def validate_python_runtime_smoke() -> dict[str, Any]:
    """Fast smoke without Docker — exercises cloud auth fail-closed and health endpoints."""
    from extensions.custom_app.app import NovaCustomExtensionApp

    app = NovaCustomExtensionApp()
    st, body = app.handle_request("GET", "/healthz", {}, None)
    ready_st, ready = app.handle_request("GET", "/readyz", {}, None)
    cloud = app.auth.authenticate({"Authorization": "Bearer FIXTURE-TOKEN-EMPLOYEE-00007"})
    prior_mode = app.settings.mode
    app.auth._mode = "cloud"
    rejected = app.auth.authenticate({"Authorization": "Bearer FIXTURE-TOKEN-EMPLOYEE-00007"})
    app.auth._mode = prior_mode
    return {
        "milestone": "M26",
        "health_status": st,
        "ready_status": ready_st,
        "ready": ready.get("ready"),
        "cloud_fixture_rejected": not rejected.ok,
        "cloud_fixture_reasons": rejected.reason_codes,
    }


if __name__ == "__main__":
    print(json.dumps(validate_python_runtime_smoke(), indent=2, sort_keys=True))
    raise SystemExit(0)