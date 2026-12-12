"""CI container security gate rollups — image vulnerabilities and Dockerfile misconfigurations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def rollup_trivy_image_vulnerabilities(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"available": False}
    payload = json.loads(path.read_text(encoding="utf-8"))
    vulns: list[dict] = []
    for result in payload.get("Results") or []:
        for row in result.get("Vulnerabilities") or []:
            vulns.append(row)
    by_cve: dict[str, dict[str, Any]] = {}
    for row in vulns:
        cve = row.get("VulnerabilityID") or "UNKNOWN"
        if cve not in by_cve:
            by_cve[cve] = {
                "severity": row.get("Severity"),
                "fixed_version": row.get("FixedVersion") or None,
            }
    crit = [c for c in by_cve.values() if c["severity"] == "CRITICAL"]
    high = [c for c in by_cve.values() if c["severity"] == "HIGH"]
    fix_crit = [c for c in crit if c["fixed_version"]]
    fix_high = [c for c in high if c["fixed_version"]]
    return {
        "available": True,
        "unique_critical": len(crit),
        "unique_high": len(high),
        "fixable_unique_critical": len(fix_crit),
        "fixable_unique_high": len(fix_high),
        "total_high_critical_rows": len(vulns),
        "residual_high_cves": sorted(
            cve
            for cve, meta in by_cve.items()
            if meta["severity"] == "HIGH" and not meta["fixed_version"]
        ),
    }


def rollup_trivy_dockerfile_misconfigurations(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"available": False}
    payload = json.loads(path.read_text(encoding="utf-8"))
    failing: list[dict[str, Any]] = []
    for result in payload.get("Results") or []:
        for row in result.get("Misconfigurations") or []:
            if row.get("Status") != "FAIL":
                continue
            sev = row.get("Severity") or "UNKNOWN"
            if sev not in ("HIGH", "CRITICAL"):
                continue
            failing.append(
                {
                    "id": row.get("ID"),
                    "severity": sev,
                    "title": row.get("Title"),
                    "start_line": (row.get("CauseMetadata") or {}).get("StartLine"),
                }
            )
    ids = sorted({str(r["id"]) for r in failing if r.get("id")})
    return {
        "available": True,
        "high_critical_fail_count": len(failing),
        "unresolved_high_critical_ids": ids,
        "failures": failing,
    }


def evaluate_deployment_security_gate(
    *,
    image_rollup: dict[str, Any],
    dockerfile_rollup: dict[str, Any],
    trivy_image_exit: int,
    trivy_dockerfile_exit: int,
    pip_audit_exit: int,
) -> dict[str, Any]:
    failures: list[str] = []
    if trivy_image_exit != 0:
        failures.append("TRIVY_IMAGE_SCAN_EXIT_NONZERO")
    if trivy_dockerfile_exit != 0:
        failures.append("TRIVY_DOCKERFILE_SCAN_EXIT_NONZERO")
    if pip_audit_exit != 0:
        failures.append("PIP_AUDIT_EXIT_NONZERO")
    if image_rollup.get("unique_critical", 0):
        failures.append("UNIQUE_CRITICAL_PRESENT")
    if image_rollup.get("fixable_unique_critical", 0):
        failures.append("FIXABLE_CRITICAL_PRESENT")
    if image_rollup.get("fixable_unique_high", 0):
        failures.append("FIXABLE_HIGH_PRESENT")
    docker_ids = dockerfile_rollup.get("unresolved_high_critical_ids") or []
    if docker_ids:
        failures.append("DOCKERFILE_HIGH_CRITICAL_MISCONFIG")
    return {
        "deployment_threshold_breached": bool(failures),
        "failure_reasons": failures,
        "dockerfile_unresolved_ids": docker_ids,
    }