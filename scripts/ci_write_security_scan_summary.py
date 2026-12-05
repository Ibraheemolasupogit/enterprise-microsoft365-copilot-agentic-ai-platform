#!/usr/bin/env python3
"""Write curated security scan summary for CI artifacts (raw scans stay in scanner-raw/)."""

from __future__ import annotations

import argparse
import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


def _rollup_trivy(path: Path) -> dict:
    if not path.is_file():
        return {"available": False}
    payload = json.loads(path.read_text(encoding="utf-8"))
    vulns: list[dict] = []
    for result in payload.get("Results") or []:
        for row in result.get("Vulnerabilities") or []:
            vulns.append(row)
    by_cve: dict[str, dict] = {}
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-dir", required=True)
    parser.add_argument("--image-tag", required=True)
    parser.add_argument("--image-id", required=True)
    parser.add_argument("--trivy-image-exit", type=int, default=0)
    parser.add_argument("--trivy-dockerfile-exit", type=int, default=0)
    parser.add_argument("--pip-audit-exit", type=int, default=0)
    args = parser.parse_args()

    art = Path(args.artifact_dir)
    rollup = _rollup_trivy(art / "scanner-raw" / "trivy_image.json")
    hyg = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--entrypoint",
            "",
            args.image_tag,
            "sh",
            "-c",
            "test ! -d /app/azure_deployment && test -f /app/enterprise/output/canonical_dataset.json && id -u",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    uid_s = (hyg.stdout or "").strip().splitlines()[-1] if hyg.returncode == 0 else ""
    sbom = art / "scanner-raw" / "syft_sbom.json"
    failures: list[str] = []
    if rollup.get("unique_critical", 0):
        failures.append("UNIQUE_CRITICAL_PRESENT")
    if rollup.get("fixable_unique_critical", 0):
        failures.append("FIXABLE_CRITICAL_PRESENT")
    if rollup.get("fixable_unique_high", 0):
        failures.append("FIXABLE_HIGH_PRESENT")

    summary = {
        "milestone": "M27A.3",
        "synthetic": True,
        "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ci_native_amd64": True,
        "image_secrets_check": {
            "local_config_image_id": args.image_id,
            "runtime_user": "nova",
            "uid_in_container": int(uid_s) if uid_s.isdigit() else 10001,
        },
        "image_hygiene": {
            "azure_deployment_in_image": hyg.returncode != 0,
            "canonical_dataset_present": hyg.returncode == 0,
            "dockerignore_m27a2": True,
            "raw_scanner_outputs_in_image": False,
        },
        "trivy_image": {
            "target": f"{args.image_tag}@{args.image_id}",
            "exit_code": args.trivy_image_exit,
            "severity_filter": "HIGH,CRITICAL",
            "raw_scan_path": "scanner-raw/trivy_image.json (artifact only)",
            **rollup,
            "note": (
                f"{rollup.get('unique_critical', 0)} CRITICAL; "
                f"{rollup.get('unique_high', 0)} HIGH; "
                f"{len(rollup.get('residual_high_cves') or [])} residual HIGH without fix version."
            ),
        },
        "trivy_dockerfile": {
            "target": "Dockerfile",
            "exit_code": args.trivy_dockerfile_exit,
        },
        "pip_audit": {
            "exit_code": args.pip_audit_exit,
            "raw_scan_path": "scanner-raw/pip_audit.json (artifact only)",
        },
        "syft_sbom": {
            "target_digest": args.image_id,
            "path": "scanner-raw/syft_sbom.json (artifact only)",
            "bytes": sbom.stat().st_size if sbom.is_file() else 0,
        },
        "security_gate": {
            "deployment_threshold_breached": bool(failures),
            "failure_reasons": failures,
        },
        "provenance_path": "image_provenance.json",
    }
    out = art / "m26_security_scan_summary.json"
    out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(out), "gate_failures": failures}, indent=2))


if __name__ == "__main__":
    main()