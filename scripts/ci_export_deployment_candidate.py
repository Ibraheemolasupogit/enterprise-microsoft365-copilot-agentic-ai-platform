#!/usr/bin/env python3
"""Export the validated native AMD64 deployment candidate image for CI artifact upload."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]


def _base_image_digest(dockerfile: Path) -> str | None:
    if not dockerfile.is_file():
        return None
    text = dockerfile.read_text(encoding="utf-8")
    match = re.search(r"@[sS][hH][aA]256:[a-f0-9]{64}", text)
    return match.group(0).lstrip("@") if match else None


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-dir", required=True)
    parser.add_argument("--image-tag", required=True)
    parser.add_argument("--expected-image-id", default="", help="Optional continuity check against scan gate")
    parser.add_argument("--workflow-run-id", default="")
    args = parser.parse_args()

    art = Path(args.artifact_dir)
    export_dir = art / "deployment-candidate"
    export_dir.mkdir(parents=True, exist_ok=True)

    proc = subprocess.run(
        ["docker", "image", "inspect", args.image_tag, "--format", "{{.Id}}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        print(json.dumps({"error": "IMAGE_INSPECT_FAILED", "stderr": proc.stderr[-500:]}), file=sys.stderr)
        return 2
    image_id = proc.stdout.strip()
    if args.expected_image_id and image_id != args.expected_image_id:
        print(
            json.dumps(
                {
                    "error": "IMAGE_ID_MISMATCH",
                    "expected": args.expected_image_id,
                    "actual": image_id,
                }
            ),
            file=sys.stderr,
        )
        return 3

    inspect = json.loads(
        subprocess.check_output(["docker", "image", "inspect", args.image_tag], text=True)
    )[0]
    tar_path = export_dir / "nova-agent-workload-deployment-candidate.tar"
    gz_path = export_dir / "nova-agent-workload-deployment-candidate.tar.gz"
    checksum_path = export_dir / "nova-agent-workload-deployment-candidate.tar.gz.sha256"

    subprocess.run(["docker", "save", "-o", str(tar_path), args.image_tag], check=True)
    with tar_path.open("rb") as src, gzip.open(gz_path, "wb", compresslevel=6) as dst:
        shutil.copyfileobj(src, dst)
    tar_path.unlink(missing_ok=True)

    archive_sha256 = _sha256_file(gz_path)
    checksum_path.write_text(f"{archive_sha256}  {gz_path.name}\n", encoding="utf-8")

    git_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=_REPO_ROOT, text=True).strip()
    short = subprocess.check_output(["git", "rev-parse", "--short=7", "HEAD"], cwd=_REPO_ROOT, text=True).strip()
    deploy_tag = f"nova-agent-workload:m27-deploy-{short}"

    provenance = {
        "milestone": "M27C.1c",
        "synthetic": True,
        "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_commit_sha": git_sha,
        "git_commit_short": short,
        "github_workflow_run_id": args.workflow_run_id or None,
        "ci_build_image_tag": args.image_tag,
        "deployment_candidate_tag": deploy_tag,
        "docker_inspect_image_id": image_id,
        "linux_amd64_manifest_digest": None,
        "image_configuration_digest": None,
        "digest_terminology_note": (
            "docker_inspect_image_id is the local buildx ID; bind ACA deployments to ACR "
            "linux/amd64 manifest digest after push — see deployment_candidate_provenance fields in CI logs."
        ),
        "os": inspect.get("Os"),
        "architecture": inspect.get("Architecture"),
        "size_bytes": inspect.get("Size"),
        "base_image_digest": _base_image_digest(_REPO_ROOT / "Dockerfile"),
        "archive_name": gz_path.name,
        "archive_bytes": gz_path.stat().st_size,
        "archive_sha256": archive_sha256,
        "import_command": f"gunzip -c {gz_path.name} | docker load",
        "note": "Published only after all native AMD64 mandatory gates succeed in the same workflow run.",
    }
    prov_path = export_dir / "deployment_candidate_provenance.json"
    prov_path.write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(prov_path), "image_id": image_id, "archive_sha256": archive_sha256}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())