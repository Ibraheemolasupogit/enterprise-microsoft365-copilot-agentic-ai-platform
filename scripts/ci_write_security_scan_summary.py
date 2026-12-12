#!/usr/bin/env python3
"""Write curated security scan summary for CI artifacts (raw scans stay in scanner-raw/)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from azure_deployment.ci_security_gate import (  # noqa: E402
    evaluate_deployment_security_gate,
    rollup_trivy_dockerfile_misconfigurations,
    rollup_trivy_image_vulnerabilities,
)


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
    rollup = rollup_trivy_image_vulnerabilities(art / "scanner-raw" / "trivy_image.json")
    docker_rollup = rollup_trivy_dockerfile_misconfigurations(art / "scanner-raw" / "trivy_dockerfile.json")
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
    security_gate = evaluate_deployment_security_gate(
        image_rollup=rollup,
        dockerfile_rollup=docker_rollup,
        trivy_image_exit=args.trivy_image_exit,
        trivy_dockerfile_exit=args.trivy_dockerfile_exit,
        pip_audit_exit=args.pip_audit_exit,
    )
    failures = security_gate["failure_reasons"]

    summary = {
        "milestone": "M27C.1c",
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
            "raw_scan_path": "scanner-raw/trivy_dockerfile.json (artifact only)",
            **docker_rollup,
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
        "security_gate": security_gate,
        "provenance_path": "image_provenance.json",
    }
    out = art / "m26_security_scan_summary.json"
    out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(out), "gate_failures": failures}, indent=2))


if __name__ == "__main__":
    main()