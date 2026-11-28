"""Microsoft 365 declarative agent package build and integrity."""

from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path
from typing import Any

from copilot.knowledge_agent.manifest import DeclarativeAgentPackageValidator
from copilot.paths import AGENT_PACKAGE_DIR
from platform_alm.paths import OUTPUT_DIR

FORBIDDEN_PACKAGE_MARKERS = (
    "FIXTURE-TOKEN",
    "BEGIN PRIVATE KEY",
    "__pycache__",
    ".db",
    ".pem",
)
REQUIRED_PACKAGE_ENTRIES = (
    "appPackage/declarativeAgent.json",
    "appPackage/manifest.json",
)


def build_package_zip(*, dest: Path | None = None) -> dict[str, Any]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    dest = dest or (OUTPUT_DIR / "nova_policy_knowledge_agent.zip")
    if dest.exists():
        dest.unlink()

    validation = DeclarativeAgentPackageValidator().validate()
    if not validation.structural_validation_passed:
        return {
            "built": False,
            "errors": validation.errors,
            "official_schema_validated": False,
        }

    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted((AGENT_PACKAGE_DIR / "appPackage").rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(AGENT_PACKAGE_DIR).as_posix())

    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    return {
        "built": True,
        "package_path": str(dest),
        "checksum_sha256": digest,
        "structural_validation_passed": True,
        "official_json_schema_validated": False,
        "tenant_importability_claimed": False,
        "inventory": validation.inventory,
        "reproducibility_notes": [
            "ZIP entry metadata may vary by builder; content paths are sorted for stable membership.",
            "checksum_sha256 is authoritative for identical source tree content.",
        ],
    }


def verify_package_contents(package_result: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    path = Path(package_result.get("package_path") or "")
    if not path.is_file():
        return {"passed": False, "errors": ["PACKAGE_MISSING"]}
    with zipfile.ZipFile(path, "r") as zf:
        names = zf.namelist()
        for required in REQUIRED_PACKAGE_ENTRIES:
            if required not in names:
                errors.append(f"MISSING_ENTRY:{required}")
        combined = b"".join(zf.read(n) for n in sorted(names))
        for marker in FORBIDDEN_PACKAGE_MARKERS:
            if marker.encode() in combined or marker in combined.decode("utf-8", errors="ignore"):
                errors.append(f"FORBIDDEN_CONTENT:{marker}")
    if package_result.get("checksum_sha256") != hashlib.sha256(path.read_bytes()).hexdigest():
        errors.append("PACKAGE_FINGERPRINT_MISMATCH")
    return {"passed": not errors, "errors": errors, "entry_count": len(names) if not errors else None}