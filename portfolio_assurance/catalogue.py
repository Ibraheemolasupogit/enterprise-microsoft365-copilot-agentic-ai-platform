"""Build machine-readable evidence catalogue for M24."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from portfolio_assurance.paths import DATA_DIR, REPO_ROOT


def build_evidence_catalogue() -> dict[str, Any]:
    seed = json.loads((DATA_DIR / "evidence_catalogue_seed.json").read_text(encoding="utf-8"))
    entries: list[dict[str, Any]] = []
    for row in seed["entries"]:
        entry = dict(row)
        for key in ("evidence_path", "source_code_path", "test_path"):
            rel = entry.get(key)
            if rel:
                entry[f"{key}_exists"] = (REPO_ROOT / rel).is_file()
        entries.append(entry)
    return {
        "milestone": "M24",
        "synthetic": True,
        "catalogue_version": seed.get("catalogue_version", "1.0.0"),
        "entry_count": len(entries),
        "entries": entries,
    }


def build_claims_matrix() -> dict[str, Any]:
    claims = json.loads((DATA_DIR / "claims_matrix.json").read_text(encoding="utf-8"))
    verified: list[dict[str, Any]] = []
    for claim in claims["claims"]:
        item = dict(claim)
        evidence = claim.get("evidence_path")
        item["evidence_verified"] = bool(evidence and (REPO_ROOT / evidence).is_file())
        verified.append(item)
    return {"claims": verified, "all_verified": all(c["evidence_verified"] for c in verified)}