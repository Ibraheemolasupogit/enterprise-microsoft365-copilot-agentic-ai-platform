"""M24 final portfolio assurance gate."""

from __future__ import annotations

from typing import Any

from portfolio_assurance.catalogue import build_claims_matrix, build_evidence_catalogue
from portfolio_assurance.checks import (
    check_canonical_synthetic_data,
    check_evidence_catalogue,
    check_financial_claims,
    check_m2_gate_unchanged,
    check_portfolio_link_integrity,
    check_prior_gates,
    check_readme_honesty,
    check_required_portfolio_docs,
)


def evaluate_portfolio_gate() -> dict[str, Any]:
    catalogue = build_evidence_catalogue()
    claims = build_claims_matrix()
    failures: list[str] = []
    failures.extend(check_canonical_synthetic_data())
    failures.extend(check_m2_gate_unchanged())
    failures.extend(check_prior_gates())
    failures.extend(check_financial_claims())
    failures.extend(check_required_portfolio_docs())
    failures.extend(check_readme_honesty())
    failures.extend(check_evidence_catalogue(catalogue))
    if not claims.get("all_verified"):
        failures.append("CLAIMS_MATRIX_UNVERIFIED")
    failures.extend(check_portfolio_link_integrity())

    return {
        "milestone": "M24",
        "synthetic": True,
        "portfolio_assurance_gate_passed": not failures,
        "failures": failures,
        "mandatory_criteria_met": not failures,
        "programme_milestones_complete": 24,
        "native_deployment_authorised": False,
        "public_repository_publication_authorised": False,
        "local_portfolio_acceptance_recommended": not failures,
        "catalogue_entry_count": catalogue["entry_count"],
        "claims_verified": claims.get("all_verified"),
        "evidence_catalogue": catalogue,
        "claims_matrix": claims,
        "disclaimer": (
            "Passing the M24 gate confirms local portfolio integrity only. "
            "It does not authorise native Microsoft deployment, Copilot licensing or public publication."
        ),
    }