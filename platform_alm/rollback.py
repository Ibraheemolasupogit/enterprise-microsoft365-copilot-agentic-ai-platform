"""Local rollback planning — technical rollback only."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from platform_alm.release_manifest import sha256_file
from platform_alm.paths import OUTPUT_DIR, RUNTIME_DIR


def plan_rollback(*, manifest: dict[str, Any], backup_root: Path | None = None) -> dict[str, Any]:
    backup_root = backup_root or (RUNTIME_DIR / "rollback_snapshots")
    backup_root.mkdir(parents=True, exist_ok=True)
    snapshot_id = manifest.get("release_id", "unknown")
    snapshot_dir = backup_root / snapshot_id
    snapshot_dir.mkdir(parents=True, exist_ok=True)

    restored: list[str] = []
    for rel, checksum in (manifest.get("artefact_checksums") or {}).items():
        src = Path(__file__).resolve().parents[1] / rel
        if not src.is_file():
            continue
        dest = snapshot_dir / Path(rel).name
        shutil.copy2(src, dest)
        restored.append(rel)
        if sha256_file(dest) != checksum:
            return {
                "completed": False,
                "reason": f"SNAPSHOT_CHECKSUM_MISMATCH:{rel}",
                "snapshot_dir": str(snapshot_dir),
            }

    return {
        "completed": True,
        "snapshot_dir": str(snapshot_dir),
        "artefacts_captured": restored,
        "compensating_transactions_required": True,
        "native_power_platform_rollback_automatic": False,
        "notes": "Git revert does not reverse persisted business transactions or managed solutions.",
    }


def verify_rollback_snapshot(snapshot_dir: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    for rel, checksum in (manifest.get("artefact_checksums") or {}).items():
        candidate = snapshot_dir / Path(rel).name
        if not candidate.is_file():
            errors.append(f"MISSING_SNAPSHOT:{rel}")
            continue
        if sha256_file(candidate) != checksum:
            errors.append(f"CHECKSUM_MISMATCH:{rel}")
    return {"valid": not errors, "errors": errors}