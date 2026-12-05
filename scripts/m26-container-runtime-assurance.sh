#!/usr/bin/env bash
# M26 container runtime assurance — loopback only; emits JSON summary on stdout tail.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE="${NOVA_IMAGE_TAG:-nova-agent-workload:m26-hardened}"
HOST_PORT="${NOVA_CONTAINER_PORT:-18080}"
export PYTHONPATH="${ROOT}"
KEY="$(python3 "${ROOT}/scripts/provision_ephemeral_delegation_signing_key.py" --shell-snippet | sed -n "s/^NOVA_A2A_SIGNING_MATERIAL='\\(.*\\)'/\\1/p" | head -1)"
OUT="${ROOT}/azure_deployment/output/m26_container_runtime_evidence.json"
DIAG_DIR="${NOVA_CONTAINER_ASSURANCE_DIAG_DIR:-}"
mkdir -p "$(dirname "${OUT}")"
[[ -n "${DIAG_DIR}" ]] && mkdir -p "${DIAG_DIR}"

if command -v docker >/dev/null 2>&1; then
  for cid in $(docker ps -q --filter "ancestor=${IMAGE}"); do
    docker stop "${cid}" >/dev/null 2>&1 || true
  done
fi

CID="$(docker run --rm -d --platform linux/amd64 \
  -p "127.0.0.1:${HOST_PORT}:8080" \
  -e NOVA_RUNTIME_MODE=local \
  -e NOVA_BIND_ALL=1 \
  -e NOVA_A2A_DELEGATION_SIGNING_KEY="${KEY}" \
  -e NOVA_BUILD_ID=m26-container-assurance \
  "${IMAGE}")"
cleanup() { docker stop "${CID}" >/dev/null 2>&1 || true; }
trap cleanup EXIT
export ASSURANCE_CID="${CID}"

BASE="http://127.0.0.1:${HOST_PORT}"
for _ in $(seq 1 120); do
  if curl -sf "${BASE}/healthz" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
sleep 5
for _ in $(seq 1 90); do
  if curl -sf "${BASE}/readyz" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
LOCAL_IMAGE_ID="$(docker image inspect "${IMAGE}" --format '{{.Id}}' 2>/dev/null || true)"

if ! PYTHONPATH=. python3 <<PY; then
import base64
import json
import os
import subprocess
import sys
import http.client as http_client
import urllib.error
import urllib.request
from pathlib import Path

BASE = "${BASE}"
OUT = Path("${OUT}")
EMPLOYEE = "FIXTURE-TOKEN-EMPLOYEE-00007"
HELPDESK = "FIXTURE-TOKEN-HELPDESK-00005"

def container_running() -> bool:
    import subprocess

    cid = os.environ.get("ASSURANCE_CID", "")
    if not cid:
        return False
    proc = subprocess.run(
        ["docker", "inspect", "-f", "{{.State.Running}}", cid],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.stdout.strip() == "true"


def _parse_response(status: int, raw: str):
    text = raw.strip()
    if not text:
        return status, {}
    try:
        return status, json.loads(text)
    except json.JSONDecodeError:
        return status, text


def _sanitize_body(raw: str, limit: int = 480) -> str:
    return " ".join(raw.split())[:limit]


def _infer_content_type(body: str) -> str:
    s = body.strip()
    if s.startswith("{"):
        return "application/json"
    if s.startswith("<"):
        return "text/html"
    return "text/plain"


def _record_http_failure(
    endpoint: str,
    method: str,
    status: int,
    raw_body: str,
    *,
    json_required: bool,
) -> None:
    evidence.setdefault("http_failures", []).append(
        {
            "endpoint": endpoint,
            "method": method,
            "http_status": status,
            "content_type_inferred": _infer_content_type(raw_body),
            "body_preview_sanitised": _sanitize_body(raw_body),
            "json_required": json_required,
        }
    )


def http_mutate_json(
    method: str,
    path: str,
    headers: dict | None = None,
    body: bytes | None = None,
    *,
    timeout: int = 240,
) -> tuple[int, dict]:
    if not container_running():
        raise RuntimeError(f"assurance container not running before {path}")
    hdrs = dict(headers or {})
    hdrs.setdefault("Content-Type", "application/json")
    status, raw = curl_get(path, timeout=timeout, method=method, headers=hdrs, body=body)
    status_p, payload = _parse_response(status, raw)
    if not isinstance(payload, dict):
        _record_http_failure(path, method, status_p, raw, json_required=True)
        evidence["container_runtime_assurance_passed"] = False
        evidence["checks_incomplete"] = True
        OUT.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        raise RuntimeError(
            f"JSON_REQUIRED:{path}:status={status_p}:preview={_sanitize_body(raw, 200)}"
        )
    return status_p, payload


def http_read(method: str, path: str, headers: dict | None = None, body: bytes | None = None, *, timeout: int = 30):
    import time

    last_exc: Exception | None = None
    for attempt in range(12):
        if not container_running():
            raise RuntimeError(f"assurance container not running before {path}")
        req = urllib.request.Request(f"{BASE}{path}", data=body, method=method)
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        req.add_header("Connection", "close")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return _parse_response(resp.status, raw)
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8")
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                payload = {"raw": raw}
            return e.code, payload
        except (urllib.error.URLError, http_client.RemoteDisconnected, TimeoutError) as exc:
            last_exc = exc
            time.sleep(min(2 + attempt, 6))
            continue
    raise last_exc if last_exc else RuntimeError(f"read request failed for {path}")


def curl_get(
    path: str,
    *,
    timeout: int = 90,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
) -> tuple[int, str]:
    cmd = [
        "curl",
        "-sS",
        "-w",
        "\nHTTP_STATUS:%{http_code}",
        "--max-time",
        str(timeout),
        "-X",
        method,
    ]
    for k, v in (headers or {}).items():
        cmd.extend(["-H", f"{k}: {v}"])
    if body is not None:
        cmd.extend(["--data-binary", "@-"])
    cmd.append(f"{BASE}{path}")
    run_kwargs: dict = {"capture_output": True, "check": False}
    if body is not None:
        run_kwargs["input"] = body
    proc = subprocess.run(cmd, **run_kwargs)
    raw_out = (proc.stdout or b"").decode("utf-8", errors="replace")
    if proc.returncode != 0 and not raw_out:
        raise RuntimeError(f"curl_failed:{path}:{proc.stderr[:200]}")
    marker = "\nHTTP_STATUS:"
    if marker not in raw_out:
        raise RuntimeError(f"curl_bad_status:{path}:{raw_out[-120:]}")
    body_text, status_line = raw_out.rsplit(marker, 1)
    try:
        status = int(status_line.strip())
    except ValueError as exc:
        raise RuntimeError(f"curl_bad_status:{path}:{status_line!r}") from exc
    return status, body_text


LOCAL_IMAGE_ID = """${LOCAL_IMAGE_ID}"""
MILESTONE = "M27A.3" if os.environ.get("NOVA_CI_NATIVE_AMD64") == "1" else "M27A.2"
evidence: dict = {
    "milestone": MILESTONE,
    "synthetic": True,
    "base_url": BASE,
    "local_config_image_id": LOCAL_IMAGE_ID,
    "checks": {},
    "diagnostics": {"host_http_client": "curl"},
}

st, health_raw = curl_get("/healthz", timeout=30)
try:
    health = json.loads(health_raw) if health_raw.strip().startswith("{") else health_raw
except json.JSONDecodeError:
    health = health_raw
import time

time.sleep(2)
st2, ready_raw = curl_get("/readyz", timeout=30)
try:
    ready = json.loads(ready_raw) if ready_raw.strip().startswith("{") else ready_raw
except json.JSONDecodeError:
    ready = ready_raw
evidence["checks"]["liveness"] = {"status": st, "body": health, "transport": "curl"}
evidence["checks"]["readiness"] = {"status": st2, "body": ready, "transport": "curl"}

st, ui = curl_get("/ui", timeout=90)
evidence["checks"]["enterprise_ui"] = {
    "status": st,
    "has_nova_branding": "NOVA Healthcare Services" in ui,
    "has_m18_lineage": "NOVA M18 Extension Portal" in ui,
    "transport": "curl",
}

st, denied_raw = curl_get("/v1/agent/chat", timeout=30)
try:
    denied = json.loads(denied_raw) if denied_raw.strip().startswith("{") else denied_raw
except json.JSONDecodeError:
    denied = denied_raw
evidence["checks"]["unauthenticated_denied"] = {"status": st, "ok": st == 401, "transport": "curl"}

msg = "My clinical laptop has failed. What should I do?"
body = json.dumps({"message": msg}).encode()
st, agent = http_mutate_json(
    "POST",
    "/v1/agent/chat",
    headers={"Authorization": f"Bearer {EMPLOYEE}", "X-Correlation-Id": "CORR-M26-CONTAINER-01"},
    body=body,
    timeout=300,
)
trace = agent.get("action_trace") or []
evidence["checks"]["agent_laptop_workflow"] = {
    "status": st,
    "correlation_id": agent.get("correlation_id"),
    "has_a2a_phase": any(r.get("phase") == "a2a_delegation" for r in trace),
    "has_mcp_phase": any(r.get("phase") == "mcp_tool" for r in trace),
    "deterministic": agent.get("deterministic"),
    "trace_phases": [r.get("phase") for r in trace],
}

st, compliance = http_mutate_json(
    "POST",
    "/v1/agent/chat",
    headers={"Authorization": f"Bearer {EMPLOYEE}"},
    body=json.dumps({"message": "What is the compliance status of my assigned device?"}).encode(),
)
evidence["checks"]["agent_compliance_query"] = {"status": st, "ok": compliance.get("ok")}

st, ops_raw = curl_get(
    "/v1/operations/dashboard",
    timeout=60,
    headers={"Authorization": f"Bearer {EMPLOYEE}"},
)
st_bv, bv_raw = curl_get(
    "/v1/business-value/dashboard",
    timeout=60,
    headers={"Authorization": f"Bearer {EMPLOYEE}"},
)
try:
    ops = json.loads(ops_raw) if ops_raw.strip().startswith("{") else ops_raw
    bv = json.loads(bv_raw) if bv_raw.strip().startswith("{") else bv_raw
except json.JSONDecodeError:
    ops, bv = ops_raw, bv_raw
evidence["checks"]["dashboards"] = {
    "operations_status": st,
    "operations_ok": ops.get("ok"),
    "business_value_status": st_bv,
    "business_value_ok": bv.get("ok"),
}

st, prep = http_mutate_json(
    "POST",
    "/v1/agent/chat",
    headers={"Authorization": f"Bearer {EMPLOYEE}"},
    body=json.dumps({"message": "I need to raise a procurement request for laptop stock approval"}).encode(),
)
evidence["checks"]["approval_prepare_trace"] = {
    "status": st,
    "tool_status": (prep.get("tool_result") or {}).get("status"),
    "approval_required_phase": any(
        (t.get("phase") == "human_approval_required") for t in (prep.get("action_trace") or [])
    ),
}

apr_http: dict[str, object] = {"skipped": True}
ap_rec = (prep.get("tool_result") or {}).get("approval") or {}
ap_id = ap_rec.get("approval_id")
ap_fp = ap_rec.get("fingerprint")
if ap_id and ap_fp:
    st_a1, dec1 = http_mutate_json(
        "POST",
        f"/v1/approvals/{ap_id}/decide",
        headers={"Authorization": f"Bearer {HELPDESK}"},
        body=json.dumps({"decision": "approve", "fingerprint": ap_fp}).encode(),
    )
    st_a2, dec2 = http_mutate_json(
        "POST",
        f"/v1/approvals/{ap_id}/decide",
        headers={"Authorization": f"Bearer {HELPDESK}"},
        body=json.dumps({"decision": "approve", "fingerprint": ap_fp}).encode(),
    )
    apr_http = {
        "approval_id": ap_id,
        "first_decide_status": st_a1,
        "first_ok": bool(dec1.get("ok")),
        "second_decide_status": st_a2,
        "second_rejected": not dec2.get("ok", True),
        "second_reasons": dec2.get("reason_codes"),
    }
evidence["checks"]["approval_replay_http"] = apr_http

st_self, self_apr = http_mutate_json(
    "POST",
    "/v1/approvals/FAKE-APR/decide",
    headers={"Authorization": f"Bearer {EMPLOYEE}"},
    body=json.dumps({"decision": "approve", "fingerprint": "x"}).encode(),
)
st_hd, hd_apr = http_mutate_json(
    "POST",
    "/v1/approvals/FAKE-APR/decide",
    headers={"Authorization": f"Bearer {HELPDESK}"},
    body=json.dumps({"decision": "approve", "fingerprint": "x"}).encode(),
)
evidence["checks"]["separation_of_duties"] = {
    "employee_decide_status": st_self,
    "employee_denied": not self_apr.get("ok", True),
    "helpdesk_decide_status": st_hd,
}

proc = subprocess.run(["docker", "logs", "${CID}"], capture_output=True, text=True, check=False)
logs = proc.stdout + proc.stderr
evidence["checks"]["structured_logs"] = {
    "has_json_logs": '"timestamp_utc"' in logs,
    "has_correlation": "correlation_id" in logs or "CORR-M26" in logs,
}

evidence["checks"]["graceful_shutdown"] = {"stop_deferred_to_script_trap": True}

# Replay: repeated identical agent request (deterministic orchestration)
st_r1, r1 = http_mutate_json(
    "POST",
    "/v1/agent/chat",
    headers={"Authorization": f"Bearer {EMPLOYEE}", "X-Correlation-Id": "CORR-M26-REPLAY-01"},
    body=json.dumps({"message": msg}).encode(),
)
st_r2, r2 = http_mutate_json(
    "POST",
    "/v1/agent/chat",
    headers={"Authorization": f"Bearer {EMPLOYEE}", "X-Correlation-Id": "CORR-M26-REPLAY-02"},
    body=json.dumps({"message": msg}).encode(),
)
evidence["checks"]["replay_observation"] = {
    "first_status": st_r1,
    "second_status": st_r2,
    "distinct_correlation_ids": r1.get("correlation_id") != r2.get("correlation_id"),
    "note": "Distinct correlation per request; business idempotency enforced in integration layer not re-tested here without shared DB",
}

# Cloud mode container (short) — optional when host emulation is unstable
if os.environ.get("NOVA_CONTAINER_ASSURANCE_SKIP_CLOUD") == "1":
    evidence["checks"]["cloud_mode"] = {"skipped": True, "reason": "NOVA_CONTAINER_ASSURANCE_SKIP_CLOUD"}
else:
    cloud_cid = subprocess.check_output(
        [
            "docker",
            "run",
            "--rm",
            "-d",
            "--platform",
            "linux/amd64",
            "-p",
            "127.0.0.1:18081:8080",
            "-e",
            "NOVA_RUNTIME_MODE=cloud",
            "-e",
            "NOVA_BIND_ALL=1",
            "-e",
            f"NOVA_A2A_DELEGATION_SIGNING_KEY=${KEY}",
            "${IMAGE}",
        ],
        text=True,
    ).strip()
    try:
        for _ in range(30):
            try:
                urllib.request.urlopen("http://127.0.0.1:18081/healthz", timeout=2)
                break
            except Exception:
                import time
                time.sleep(1)
        # Override base for cloud port
        req = urllib.request.Request(
            "http://127.0.0.1:18081/v1/agent/chat",
            data=b'{"message":"test"}',
            method="POST",
            headers={"Authorization": "Bearer FIXTURE-TOKEN-EMPLOYEE-00007", "Content-Type": "application/json"},
        )
        try:
            urllib.request.urlopen(req, timeout=10)
            cloud_status = 200
            cloud_body = {}
        except urllib.error.HTTPError as e:
            cloud_status = e.code
            cloud_body = json.loads(e.read().decode("utf-8"))
        req2 = urllib.request.Request(
            "http://127.0.0.1:18081/v1/agent/chat",
            data=b'{"message":"test"}',
            method="POST",
            headers={
                "Authorization": "Bearer not-a-fixture",
                "X-MS-CLIENT-PRINCIPAL": "not-valid-base64",
                "Content-Type": "application/json",
            },
        )
        try:
            urllib.request.urlopen(req2, timeout=10)
            spoof_status = 200
            spoof_body = {}
        except urllib.error.HTTPError as e:
            spoof_status = e.code
            spoof_body = json.loads(e.read().decode("utf-8"))
        forged = {
            "auth_typ": "aad",
            "claims": [{"typ": "roles", "val": "Nova.Employee"}],
            "userId": "FORGED-SYN-PRINCIPAL-001",
        }
        forged_b64 = base64.b64encode(json.dumps(forged).encode("utf-8")).decode("ascii")
        req3 = urllib.request.Request(
            "http://127.0.0.1:18081/v1/agent/chat",
            data=b'{"message":"What is the compliance status of my assigned device?"}',
            method="POST",
            headers={
                "X-MS-CLIENT-PRINCIPAL": forged_b64,
                "Content-Type": "application/json",
            },
        )
        try:
            urllib.request.urlopen(req3, timeout=15)
            forged_status = 200
            forged_body = {}
        except urllib.error.HTTPError as e:
            forged_status = e.code
            forged_body = json.loads(e.read().decode("utf-8"))
        evidence["checks"]["cloud_mode"] = {
            "fixture_rejected_status": cloud_status,
            "fixture_reasons": cloud_body.get("reason_codes"),
            "untrusted_principal_status": spoof_status,
            "untrusted_reasons": spoof_body.get("reason_codes") if spoof_status != 200 else [],
            "forged_mapped_principal_without_easy_auth_status": forged_status,
            "forged_mapped_principal_accepted_locally": forged_status == 200,
            "easy_auth_ingress_required_m27": True,
            "m27_blocker": "Application trusts X-MS-CLIENT-PRINCIPAL when present; ACA must strip/forged headers at ingress",
        }
    finally:
        subprocess.run(["docker", "stop", cloud_cid], capture_output=True)

cid = os.environ.get("ASSURANCE_CID", "")
idem: dict[str, object] = {"skipped": True}
if cid:
    idem_script = '''
import json
from pathlib import Path
from multi_agent.orchestration.engine import MultiAgentOrchestrator
db = Path("/tmp/m26_idem_probe.db")
orch = MultiAgentOrchestrator(db)
orch.reset()
orch_id = "ORCH-M26-IDEM-PROBE"
corr = "CORR-M26-IDEM"
idem = "M26-IDEM-STATIC-KEY"
orch._db.create_orchestration(
    orchestration_id=orch_id,
    correlation_id=corr,
    initiating_employee_id="STAFF-SYN-00007",
    coordinating_agent_id=orch.COORDINATOR_ID,
    plan={"phases": [], "idempotency_probe": True},
)
first = orch.exercise_duplicate_suppression(
    orchestration_id=orch_id,
    initiating_employee_id="STAFF-SYN-00007",
    correlation_id=corr,
    idempotency_key=idem,
)
second = orch.exercise_duplicate_suppression(
    orchestration_id=orch_id,
    initiating_employee_id="STAFF-SYN-00007",
    correlation_id=corr,
    idempotency_key=idem,
)
print(json.dumps({"first": first, "second": second, "duplicate_suppressed_on_second": second.get("duplicate_suppressed")}))
'''
    proc = subprocess.run(["docker", "exec", cid, "python3", "-c", idem_script], capture_output=True, text=True, check=False)
    if proc.returncode == 0 and proc.stdout.strip():
        idem_payload = json.loads(proc.stdout)
        idem = {
            "orchestration_duplicate_probe": True,
            "first": idem_payload.get("first"),
            "second": idem_payload.get("second"),
            "duplicate_suppressed_on_second": bool(idem_payload.get("duplicate_suppressed_on_second")),
        }
    else:
        idem = {"orchestration_duplicate_probe": False, "stderr_tail": (proc.stderr or proc.stdout)[-400:]}
evidence["checks"]["idempotency_orchestration"] = idem

rest_idem: dict[str, object] = {"skipped": True}
if cid:
    rest_script = '''
import json
import urllib.error
import urllib.request
from copilot.operations_concierge.contracts import ToolInvocationPlan
from integration.services.runtime_context import build_enterprise_operations

REST = "http://127.0.0.1:18765"
EMP = "FIXTURE-TOKEN-EMPLOYEE-00007"
HD = "FIXTURE-TOKEN-HELPDESK-00005"
IDEM = "M26-REST-IDEM-STATIC"
ops = build_enterprise_operations()
authz = ops._authz

def post(path, token, payload, extra=None):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    if extra:
        headers.update(extra)
    req = urllib.request.Request(
        f"{REST}{path}",
        data=json.dumps(payload).encode(),
        method="POST",
        headers=headers,
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            body = {"raw": raw}
        return e.code, body

def seed_approve_execute(round_no: int) -> dict:
    params = {
        "title": "M26 REST idempotency",
        "category": "general",
        "device_id": "DEV-SYN-00007",
        "idempotency_key": IDEM,
    }
    plan = ToolInvocationPlan(
        tool_id="service_request_prepare",
        transaction_kind="execute",
        parameters=params,
        action_version="1.0.0",
        requires_approval=True,
    )
    approval, errors = authz.create_approval_request(
        plan=plan,
        requester_employee_id="STAFF-SYN-00007",
        approver_employee_id="STAFF-SYN-00005",
        resource_id="DEV-SYN-00007",
    )
    if not approval:
        return {"round": round_no, "error": "approval_create_failed", "reasons": errors}
    code, decide = post(
        f"/v1/approvals/{approval.approval_id}/decide",
        HD,
        {"decision": "approve", "expected_fingerprint": approval.fingerprint},
    )
    if code != 200:
        return {"round": round_no, "error": "decide_failed", "http_status": code, "body": decide}
    body = {
        "target_tool": "nova_service_request_prepare_v1",
        "parameters": params,
        "approval_id": approval.approval_id,
    }
    _, result = post("/v1/actions/execute", EMP, body, {"Idempotency-Key": IDEM})
    return {"round": round_no, "status": result.get("status"), "output": result.get("output")}

first = seed_approve_execute(1)
second = seed_approve_execute(2)
replay = bool((second.get("output") or {}).get("idempotent_replay"))
out = {
    "first_round": first,
    "second_round": second,
    "second_idempotent_replay": replay,
    "duplicate_suppressed_on_second": second.get("status") == "success" and replay,
    "note": "Approval seeded via shared SQLite authz engine; execute via loopback REST /v1/actions/execute",
}
print(json.dumps(out))
'''
    proc_rest = subprocess.run(
        ["docker", "exec", cid, "python3", "-c", rest_script],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_rest.returncode == 0 and proc_rest.stdout.strip():
        rest_payload = json.loads(proc_rest.stdout)
        rest_idem = {
            "integration_rest_loopback_probe": True,
            **rest_payload,
        }
    else:
        rest_idem = {
            "integration_rest_loopback_probe": False,
            "stderr_tail": (proc_rest.stderr or proc_rest.stdout)[-500:],
        }
evidence["checks"]["integration_rest_idempotency"] = rest_idem

passed = (
    evidence["checks"]["liveness"]["status"] == 200
    and evidence["checks"]["readiness"]["status"] == 200
    and evidence["checks"]["enterprise_ui"]["has_nova_branding"]
    and evidence["checks"]["agent_laptop_workflow"]["status"] == 200
    and evidence["checks"]["agent_laptop_workflow"]["has_a2a_phase"]
    and evidence["checks"]["agent_laptop_workflow"]["has_mcp_phase"]
    and evidence["checks"]["unauthenticated_denied"]["status"] == 401
    and (
        evidence["checks"]["cloud_mode"].get("skipped")
        or evidence["checks"]["cloud_mode"].get("fixture_rejected_status") == 401
    )
    and evidence["checks"]["separation_of_duties"]["employee_denied"]
    and evidence["checks"].get("idempotency_orchestration", {}).get("duplicate_suppressed_on_second", False)
    and (
        evidence["checks"].get("approval_replay_http", {}).get("second_rejected") is True
        or evidence["checks"].get("approval_replay_http", {}).get("skipped")
    )
    and evidence["checks"].get("integration_rest_idempotency", {}).get("duplicate_suppressed_on_second", False)
)
orch_idem = evidence["checks"].get("idempotency_orchestration", {}).get("duplicate_suppressed_on_second", False)
rest_dup = evidence["checks"].get("integration_rest_idempotency", {}).get("duplicate_suppressed_on_second", False)
evidence["container_idempotency_verified"] = bool(orch_idem and rest_dup)
evidence["container_runtime_assurance_passed"] = passed
OUT.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(json.dumps({"passed": passed, "out": str(OUT), "browser_url_local_mode": BASE + "/ui?section=agent"}, indent=2))
sys.exit(0 if passed else 1)
PY
  PYTHONPATH=. python3 - <<FAILPY
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

out = Path("azure_deployment/output/m26_container_runtime_evidence.json")
diag_dir = os.environ.get("NOVA_CONTAINER_ASSURANCE_DIAG_DIR", "")
payload = {}
if out.is_file():
    try:
        payload = json.loads(out.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        payload = {}
milestone = "M27A.3" if os.environ.get("NOVA_CI_NATIVE_AMD64") == "1" else "M27A.2"
container_diag = {}
cid = os.environ.get("ASSURANCE_CID", "")
if cid:
    logs = subprocess.run(
        ["docker", "logs", "--tail", "200", cid],
        capture_output=True,
        text=True,
        check=False,
    )
    state = subprocess.run(
        ["docker", "inspect", "-f", "{{.State.Status}}", cid],
        capture_output=True,
        text=True,
        check=False,
    )
    container_diag = {
        "container_id": cid,
        "process_status": (state.stdout or "").strip(),
        "logs_tail": (logs.stdout or logs.stderr or "")[-8000:],
    }
    if diag_dir:
        p = Path(diag_dir)
        p.mkdir(parents=True, exist_ok=True)
        (p / "container_logs_tail.txt").write_text(container_diag.get("logs_tail", ""), encoding="utf-8")
        (p / "container_failure.json").write_text(
            json.dumps(container_diag, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
failure_payload = {
    "milestone": milestone,
    "synthetic": True,
    "base_url": """${BASE}""",
    "local_config_image_id": """${LOCAL_IMAGE_ID}""",
    "container_runtime_assurance_passed": False,
    "container_idempotency_verified": False,
    "last_run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "failure_note": "Assurance driver exited non-zero; see http_failures and assurance-diagnostics artifacts",
    "checks": payload.get("checks") if isinstance(payload.get("checks"), dict) else {},
    "http_failures": payload.get("http_failures", []),
    "container_diagnostics": container_diag,
    "checks_incomplete": True,
    "assurance_exit_code": 1,
}
out.write_text(json.dumps(failure_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
if diag_dir:
    Path(diag_dir, "m26_container_runtime_evidence.failed.json").write_text(
        out.read_text(encoding="utf-8"), encoding="utf-8"
    )
FAILPY
  exit 1
fi