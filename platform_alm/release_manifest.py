"""Release manifest and artefact integrity validation."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from platform_alm.paths import DATA_DIR, REPO_ROOT


def git_head() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


def git_status_porcelain() -> str:
    try:
        return subprocess.check_output(["git", "status", "--porcelain"], cwd=REPO_ROOT, text=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


MANDATORY_GATE_EVIDENCE = {
    "m19_local_security_assessment.json": REPO_ROOT / "security_assurance" / "output" / "local_security_readiness_assessment.json",
    "m20_evaluation_gate.json": REPO_ROOT / "agent_evaluation" / "output" / "evaluation_readiness_gate.json",
}


def validate_release_prerequisites() -> dict[str, Any]:
    errors: list[str] = []
    for label, path in MANDATORY_GATE_EVIDENCE.items():
        if not path.is_file():
            errors.append(f"MISSING_MANDATORY_EVIDENCE:{label}")
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        if label.startswith("m19") and not payload.get("local_security_assurance_gate_passed"):
            errors.append("M19_GATE_EVIDENCE_FAILED")
        if label.startswith("m20") and not payload.get("evaluation_gate_passed"):
            errors.append("M20_GATE_EVIDENCE_FAILED")
    return {"valid": not errors, "errors": errors}


def build_release_manifest(*, release_id: str, intended_environment: str) -> dict[str, Any]:
    contracts = json.loads((DATA_DIR / "interface_contract_versions.json").read_text(encoding="utf-8"))
    env_schema = json.loads((DATA_DIR / "environment_contracts.json").read_text(encoding="utf-8"))
    m4_manifest = json.loads((REPO_ROOT / "enterprise" / "output" / "manifest.json").read_text(encoding="utf-8"))

    source_artefacts = [
        REPO_ROOT / "enterprise" / "output" / "manifest.json",
        REPO_ROOT / "integration" / "rest" / "openapi.yaml",
        REPO_ROOT / "agent_evaluation" / "data" / "golden_evaluation_dataset.json",
        REPO_ROOT / "security_assurance" / "data" / "control_catalogue.json",
    ]
    source_checksums = {str(p.relative_to(REPO_ROOT)): sha256_file(p) for p in source_artefacts if p.is_file()}

    package_zip = REPO_ROOT / "platform_alm" / "output" / "nova_policy_knowledge_agent.zip"
    generated_package_checksums: dict[str, str] = {}
    if package_zip.is_file():
        generated_package_checksums["platform_alm/output/nova_policy_knowledge_agent.zip"] = sha256_file(package_zip)

    dirty = bool(git_status_porcelain().strip())
    commit = git_head()

    return {
        "release_id": release_id,
        "source_commit": commit,
        "build_basis": "dirty_working_tree" if dirty else "committed_source_tree",
        "working_tree_dirty": dirty,
        "commit_exclusive_claim_valid": not dirty,
        "provenance_warning": (
            "Artefacts incorporate uncommitted working-tree changes; not exclusively from source commit."
            if dirty
            else None
        ),
        "intended_environment": intended_environment,
        "synthetic": True,
        "component_versions": contracts.get("components", {}),
        "dependency_manifest_status": "direct_pip_requirements_pinned_transitive_not_fully_locked",
        "configuration_schema_version": env_schema.get("schema_version"),
        "evaluation_dataset_version": contracts.get("components", {}).get("evaluation_dataset"),
        "evaluation_policy_version": "agent_evaluation/data/evaluation_threshold_policy.json",
        "security_control_catalogue_version": "security_assurance/data/control_catalogue.json",
        "interface_contract_versions": contracts.get("interfaces", {}),
        "m4_canonical_checksum_sha256": m4_manifest.get("checksum_sha256"),
        "source_artefact_checksums": source_checksums,
        "generated_package_checksums": generated_package_checksums,
        "artefact_checksums": {**source_checksums, **generated_package_checksums},
        "cryptographic_signing_implemented": False,
        "sbom_generated": False,
        "known_limitations": [
            "Manifest fingerprints working-tree content when dirty.",
            "Not a cryptographically signed supply-chain attestation.",
            "SBOM and cryptographic signing are design-only in M21.",
            "Native Microsoft platform deployment not executed.",
        ],
    }


def validate_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    if not manifest.get("release_id"):
        errors.append("MISSING_RELEASE_ID")
    if manifest.get("working_tree_dirty") and manifest.get("commit_exclusive_claim_valid"):
        errors.append("DIRTY_TREE_WITH_EXCLUSIVE_CLAIM")
    if manifest.get("build_basis") == "committed_source_tree" and manifest.get("working_tree_dirty"):
        errors.append("INCONSISTENT_PROVENANCE")
    for rel_path, expected in (manifest.get("artefact_checksums") or {}).items():
        path = REPO_ROOT / rel_path
        if not path.is_file():
            errors.append(f"MISSING_ARTEFACT:{rel_path}")
            continue
        if sha256_file(path) != expected:
            errors.append(f"CHECKSUM_MISMATCH:{rel_path}")
    return {"valid": not errors, "errors": errors}