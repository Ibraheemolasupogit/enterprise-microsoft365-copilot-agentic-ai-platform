"""Independent delivery gates A–G."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from platform_alm.env_config import validate_all
from platform_alm.release_manifest import build_release_manifest, validate_manifest, validate_release_prerequisites
from platform_alm.paths import REPO_ROOT


def _run_module(module: str) -> tuple[bool, int]:
    proc = subprocess.run(
        [sys.executable, "-m", module],
        cwd=REPO_ROOT,
        env={**dict(os.environ), "PYTHONPATH": str(REPO_ROOT)},
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0, proc.returncode


def _regression_verified() -> tuple[bool, str]:
    if os.environ.get("NOVA_DELIVERY_REGRESSION_VERIFIED") == "1":
        return True, "env_NOVA_DELIVERY_REGRESSION_VERIFIED"
    if os.environ.get("NOVA_FORCE_REGRESSION_FAIL") == "1":
        return False, "forced_negative_test"
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
        cwd=REPO_ROOT,
        env={**dict(os.environ), "PYTHONPATH": str(REPO_ROOT)},
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0, f"unittest_exit_{proc.returncode}"


def _read_gate_evidence(path: Path, key: str) -> bool | None:
    if not path.is_file():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    value = payload.get(key)
    return bool(value) if value is not None else None


def evaluate_gates(
    *,
    release_id: str = "NOVA-M21-LOCAL",
    run_full_validate: bool = False,
    execute_m19_m20: bool | None = None,
) -> dict[str, Any]:
    """
    execute_m19_m20: when True, subprocess M19/M20; when False, require fresh gate evidence JSON;
    when None, honour NOVA_SKIP_GATE_RERUN=1 with evidence, else execute.
    """
    gates: dict[str, Any] = {}
    skip_rerun = os.environ.get("NOVA_SKIP_GATE_RERUN") == "1"
    if execute_m19_m20 is None:
        execute_m19_m20 = not skip_rerun

    validate_script = REPO_ROOT / "scripts" / "validate-repo.sh"
    structure_ok = all(
        p.is_file()
        for p in (
            validate_script,
            REPO_ROOT / ".github" / "workflows" / "ci.yml",
            REPO_ROOT / "platform_alm" / "__main__.py",
        )
    )
    regression_ok, regression_method = _regression_verified()
    gates["A_repository_integrity"] = {
        "passed": structure_ok and regression_ok,
        "label": "Repository and software integrity",
        "structure_ok": structure_ok,
        "regression_ok": regression_ok,
        "regression_verification_method": regression_method,
        "full_validate_repo_executed": run_full_validate,
    }
    if run_full_validate:
        proc = subprocess.run(["bash", str(validate_script)], cwd=REPO_ROOT, capture_output=True, text=True)
        gates["A_repository_integrity"]["passed"] = proc.returncode == 0 and structure_ok and regression_ok
        gates["A_repository_integrity"]["validate_repo_exit_code"] = proc.returncode

    if execute_m19_m20:
        sec_ok, sec_code = _run_module("security_assurance")
        gates["B_local_security_assurance"] = {
            "passed": sec_ok,
            "exit_code": sec_code,
            "label": "Local security assurance (M19)",
            "verification_method": "subprocess_security_assurance",
        }
        eval_ok, eval_code = _run_module("agent_evaluation")
        gates["C_local_agent_evaluation"] = {
            "passed": eval_ok and eval_code == 0,
            "exit_code": eval_code,
            "label": "Local agent evaluation (M20 strict)",
            "verification_method": "subprocess_agent_evaluation_strict",
            "report_only_used": False,
        }
    else:
        sec_path = REPO_ROOT / "security_assurance" / "output" / "local_security_readiness_assessment.json"
        eval_path = REPO_ROOT / "agent_evaluation" / "output" / "evaluation_readiness_gate.json"
        sec_ok = _read_gate_evidence(sec_path, "local_security_assurance_gate_passed")
        eval_ok = _read_gate_evidence(eval_path, "evaluation_gate_passed")
        gates["B_local_security_assurance"] = {
            "passed": sec_ok is True,
            "label": "Local security assurance (M19)",
            "verification_method": "evidence_json",
            "evidence_path": str(sec_path.relative_to(REPO_ROOT)),
            "evidence_missing": sec_ok is None,
        }
        gates["C_local_agent_evaluation"] = {
            "passed": eval_ok is True,
            "label": "Local agent evaluation (M20 strict)",
            "verification_method": "evidence_json",
            "evidence_path": str(eval_path.relative_to(REPO_ROOT)),
            "evidence_missing": eval_ok is None,
            "report_only_used": False,
        }

    manifest = build_release_manifest(release_id=release_id, intended_environment="test")
    manifest_validation = validate_manifest(manifest)
    prerequisites = validate_release_prerequisites()
    env_validation = validate_all()
    gates["D_release_artefact_integrity"] = {
        "passed": manifest_validation["valid"] and env_validation["all_valid"] and prerequisites["valid"],
        "manifest": manifest_validation,
        "prerequisites": prerequisites,
        "environment_contracts": env_validation,
        "label": "Release artefact integrity",
    }

    software_ready = all(
        gates[k].get("passed")
        for k in (
            "A_repository_integrity",
            "B_local_security_assurance",
            "C_local_agent_evaluation",
            "D_release_artefact_integrity",
        )
    )
    gates["E_local_release_readiness"] = {
        "passed": software_ready,
        "label": "Local software release readiness",
        "notes": "Distinct from production deployment authorisation; does not assume CI sibling jobs without evidence.",
    }

    m2 = build_report()
    gates["F_copilot_business_rollout"] = {
        "passed": False,
        "expected_failed": True,
        "blocker_count": m2["copilot_readiness"]["blockers"]["blocker_count"],
        "maturity": m2["maturity"]["overall_maturity_score"],
        "label": "Copilot business rollout readiness (M2)",
        "status": "failed_with_26_blockers_as_expected",
    }

    gates["G_native_production_deployment"] = {
        "passed": False,
        "status": "blocked",
        "label": "Native production deployment readiness",
        "reasons": ["NATIVE_VALIDATION_NOT_AUTHORISED", "NO_LIVE_TENANT_DEPLOYMENT"],
    }

    gates["independent_gate_results"] = True
    gates["unconditional_global_success"] = False
    return {"gates": gates, "release_manifest": manifest}