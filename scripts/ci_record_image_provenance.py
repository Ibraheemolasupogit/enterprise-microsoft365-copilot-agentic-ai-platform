#!/usr/bin/env python3
"""Record CI image provenance — binds scans to the actual built image ID."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def _base_image_digest(dockerfile: Path) -> str | None:
    if not dockerfile.is_file():
        return None
    text = dockerfile.read_text(encoding="utf-8")
    match = re.search(
        r"PYTHON_BASE_IMAGE=.*?@sha256:[a-f0-9]{64}",
        text,
        flags=re.I | re.S,
    )
    if match:
        return match.group(0).split("@", 1)[-1]
    return None


def _trivy_db_timestamp() -> str | None:
    proc = subprocess.run(["trivy", "--version"], capture_output=True, text=True, check=False)
    for line in (proc.stdout or "").splitlines():
        if "DownloadedAt:" in line:
            return line.split("DownloadedAt:", 1)[1].strip()
    return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-dir", required=True)
    parser.add_argument("--image-tag", required=True)
    parser.add_argument("--platform", default="linux/amd64")
    parser.add_argument("--phase", choices=["pre_build", "post_build"], required=True)
    parser.add_argument("--image-id", default="")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    out = Path(args.artifact_dir) / "image_provenance.json"
    payload: dict = {}
    if out.is_file():
        payload = json.loads(out.read_text(encoding="utf-8"))

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload.update(
        {
            "milestone": "M27A.3",
            "synthetic": True,
            "git_commit_sha": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=root, text=True
            ).strip(),
            "git_commit_short": subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"], cwd=root, text=True
            ).strip(),
            "image_tag": args.image_tag,
            "target_platform": args.platform,
            "target_architecture": "amd64",
            "runner_note": "GitHub Actions ubuntu-latest (native AMD64)",
            "base_image_digest": _base_image_digest(root / "Dockerfile"),
            "local_reference_image_id_note": (
                "sha256:82de8cee760872dcbdc634f4ab0cf3b29ca18de2fe6560e41653c592923b99b2 "
                "was validated locally; CI rebuild may differ — do not equate without digest match."
            ),
            "trivy_db_downloaded_at": _trivy_db_timestamp(),
        }
    )
    if args.phase == "pre_build":
        payload["build_started_utc"] = now
    if args.phase == "post_build":
        payload["build_completed_utc"] = now
        payload["container_image_id"] = args.image_id
        payload["provenance_binding"] = (
            "Security scan, runtime assurance and SBOM in this CI run must reference container_image_id."
        )

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(out), "phase": args.phase}, indent=2))


if __name__ == "__main__":
    main()