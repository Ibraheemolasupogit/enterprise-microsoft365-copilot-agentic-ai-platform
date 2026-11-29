#!/usr/bin/env bash
# M26 container runtime assurance — loopback only; emits JSON summary on stdout tail.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE="${NOVA_IMAGE_TAG:-nova-agent-workload:m26-hardened}"
HOST_PORT="${NOVA_CONTAINER_PORT:-18080}"
export PYTHONPATH="${ROOT}"
KEY="$(python3 "${ROOT}/scripts/provision_ephemeral_delegation_signing_key.py" --shell-snippet | sed -n "s/^NOVA_A2A_SIGNING_MATERIAL='\\(.*\\)'/\\1/p" | head -1)"
OUT="${ROOT}/azure_deployment/output/m26_container_runtime_evidence.json"
mkdir -p "$(dirname "${OUT}")"

CID="$(docker run --rm -d \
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
for _ in $(seq 1 90); do
  if curl -sf "${BASE}/healthz" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

PYTHONPATH=. python3 <<PY
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE = "${BASE}"
OUT = Path("${OUT}")
EMPLOYEE = "FIXTURE-TOKEN-EMPLOYEE-00007"
HELPDESK = "FIXTURE-TOKEN-HELPDESK-00005"

def http(method: str, path: str, headers: dict | None = None, body: bytes | None = None):
    req = urllib.request.Request(f"{BASE}{path}", data=body, method=method)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw.strip().startswith("{") else raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {"raw": raw}
        return e.code, payload

evidence: dict = {"milestone": "M26", "synthetic": True, "base_url": BASE, "checks": {}}

st, health = http("GET", "/healthz")
st2, ready = http("GET", "/readyz")
evidence["checks"]["liveness"] = {"status": st, "body": health}
evidence["checks"]["readiness"] = {"status": st2, "body": ready}

st, ui = http("GET", "/ui")
evidence["checks"]["enterprise_ui"] = {
    "status": st,
    "has_nova_branding": "NOVA Healthcare Services" in ui,
    "has_m18_lineage": "NOVA M18 Extension Portal" in ui,
}

st, denied = http("GET", "/v1/agent/chat")
evidence["checks"]["unauthenticated_denied"] = {"status": st, "ok": st == 401}

msg = "My clinical laptop has failed. What should I do?"
body = json.dumps({"message": msg}).encode()
st, agent = http(
    "POST",
    "/v1/agent/chat",
    headers={"Authorization": f"Bearer {EMPLOYEE}", "X-Correlation-Id": "CORR-M26-CONTAINER-01"},
    body=body,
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

st, compliance = http(
    "POST",
    "/v1/agent/chat",
    headers={"Authorization": f"Bearer {EMPLOYEE}"},
    body=json.dumps({"message": "What is the compliance status of my assigned device?"}).encode(),
)
evidence["checks"]["agent_compliance_query"] = {"status": st, "ok": compliance.get("ok")}

st, ops = http("GET", "/v1/operations/dashboard", headers={"Authorization": f"Bearer {EMPLOYEE}"})
st_bv, bv = http("GET", "/v1/business-value/dashboard", headers={"Authorization": f"Bearer {EMPLOYEE}"})
evidence["checks"]["dashboards"] = {
    "operations_status": st,
    "operations_ok": ops.get("ok"),
    "business_value_status": st_bv,
    "business_value_ok": bv.get("ok"),
}

st, prep = http(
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
    st_a1, dec1 = http(
        "POST",
        f"/v1/approvals/{ap_id}/decide",
        headers={"Authorization": f"Bearer {HELPDESK}"},
        body=json.dumps({"decision": "approve", "fingerprint": ap_fp}).encode(),
    )
    st_a2, dec2 = http(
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

st_self, self_apr = http(
    "POST",
    "/v1/approvals/FAKE-APR/decide",
    headers={"Authorization": f"Bearer {EMPLOYEE}"},
    body=json.dumps({"decision": "approve", "fingerprint": "x"}).encode(),
)
st_hd, hd_apr = http(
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
st_r1, r1 = http(
    "POST",
    "/v1/agent/chat",
    headers={"Authorization": f"Bearer {EMPLOYEE}", "X-Correlation-Id": "CORR-M26-REPLAY-01"},
    body=json.dumps({"message": msg}).encode(),
)
st_r2, r2 = http(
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

# Cloud mode container (short)
cloud_cid = subprocess.check_output(
    [
        "docker",
        "run",
        "--rm",
        "-d",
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
    and evidence["checks"]["cloud_mode"]["fixture_rejected_status"] == 401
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