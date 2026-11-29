"""Sanitised Trivy triage — unique CVE rollup for M26 security remediation."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from extensions.paths import REPO_ROOT

OUTPUT = REPO_ROOT / "azure_deployment/output/m26_vulnerability_triage.json"


def _trivy_db_meta() -> dict[str, Any]:
    proc = subprocess.run(["trivy", "--version"], capture_output=True, text=True, check=False)
    meta: dict[str, Any] = {"trivy_version_output": proc.stdout.strip(), "synthetic": True}
    for line in proc.stdout.splitlines():
        if "UpdatedAt:" in line:
            meta["vulnerability_db_updated_at"] = line.split("UpdatedAt:", 1)[1].strip()
        if "DownloadedAt:" in line:
            meta["vulnerability_db_downloaded_at"] = line.split("DownloadedAt:", 1)[1].strip()
    return meta


def triage_image(*, image: str, label: str) -> dict[str, Any]:
    proc = subprocess.run(
        ["trivy", "image", "--severity", "HIGH,CRITICAL", "--format", "json", image],
        capture_output=True,
        text=True,
        check=False,
    )
    payload = json.loads(proc.stdout or "{}") if proc.returncode in (0, 1) else {}
    vulns: list[dict[str, Any]] = []
    for result in payload.get("Results") or []:
        target = result.get("Target", "")
        source_class = result.get("Class", "")
        for row in result.get("Vulnerabilities") or []:
            vulns.append({**row, "_scan_target": target, "_source_class": source_class})

    by_cve: dict[str, dict[str, Any]] = {}
    for row in vulns:
        cve = row.get("VulnerabilityID") or "UNKNOWN"
        if cve not in by_cve:
            by_cve[cve] = {
                "cve": cve,
                "severity": row.get("Severity"),
                "pkg_name": row.get("PkgName"),
                "installed_version": row.get("InstalledVersion"),
                "fixed_version": row.get("FixedVersion") or None,
                "status": row.get("Status"),
                "source_class": row.get("_source_class"),
                "scan_target": row.get("_scan_target"),
                "title": row.get("Title"),
                "primary_url": row.get("PrimaryURL"),
                "data_source": (row.get("DataSource") or {}).get("Name"),
            }

    crit = [c for c in by_cve.values() if c["severity"] == "CRITICAL"]
    high = [c for c in by_cve.values() if c["severity"] == "HIGH"]
    fixable_crit = [c for c in crit if c["fixed_version"]]
    fixable_high = [c for c in high if c["fixed_version"]]

    return {
        "label": label,
        "image": image,
        "trivy_exit_code": proc.returncode,
        "finding_rows_high_critical": len(vulns),
        "unique_cve_count": len(by_cve),
        "severity_unique_counts": dict(Counter(c["severity"] for c in by_cve.values())),
        "unique_critical": len(crit),
        "unique_high": len(high),
        "fixable_unique_critical": len(fixable_crit),
        "fixable_unique_high": len(fixable_high),
        "unique_cves": sorted(by_cve.values(), key=lambda x: (x["severity"] or "", x["cve"])),
    }


def write_triage(*, before_image: str, after_image: str | None = None) -> dict[str, Any]:
    report: dict[str, Any] = {
        "milestone": "M26",
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "trivy_db": _trivy_db_meta(),
        "before": triage_image(image=before_image, label="before"),
    }
    if after_image:
        report["after"] = triage_image(image=after_image, label="after")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    image = sys.argv[1] if len(sys.argv) > 1 else "nova-agent-workload:m26-local"
    after = sys.argv[2] if len(sys.argv) > 2 else None
    print(json.dumps(write_triage(before_image=image, after_image=after), indent=2)[:4000])