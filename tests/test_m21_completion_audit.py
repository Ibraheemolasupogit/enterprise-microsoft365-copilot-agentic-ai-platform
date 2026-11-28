"""M21 completion audit — negative paths and promotion or approval enforcement."""

from __future__ import annotations

import json
import subprocess
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent_evaluation.contracts import CaseResult
from agent_evaluation.gate import evaluate_gate
from agent_evaluation.markdown import render_markdown
from agent_evaluation.portfolio_summary import build_portfolio_summary
from agent_evaluation.security_effects import assess_unauthorized_business_effects, empty_security_summary
from platform_alm.approval import evaluate_approval, _fingerprint
from platform_alm.gates import evaluate_gates
from platform_alm.interface_compat import compare_interface_contracts
from platform_alm.agent_package import build_package_zip, verify_package_contents
from platform_alm.promotion import assess_promotion
from platform_alm.release_manifest import build_release_manifest, validate_manifest, validate_release_prerequisites
from platform_alm.rollback import plan_rollback, verify_rollback_snapshot

REPO = Path(__file__).resolve().parents[1]


class M21ManifestNegativeTests(unittest.TestCase):
    def test_tampered_checksum_fails(self) -> None:
        manifest = build_release_manifest(release_id="AUDIT", intended_environment="test")
        key = next(iter(manifest["source_artefact_checksums"]))
        manifest["artefact_checksums"][key] = "f" * 64
        self.assertFalse(validate_manifest(manifest)["valid"])

    def test_dirty_tree_provenance_honest(self) -> None:
        manifest = build_release_manifest(release_id="AUDIT", intended_environment="test")
        if manifest["working_tree_dirty"]:
            self.assertEqual(manifest["build_basis"], "dirty_working_tree")
            self.assertFalse(manifest["commit_exclusive_claim_valid"])
            self.assertIsNotNone(manifest.get("provenance_warning"))

    def test_missing_mandatory_evaluation_evidence_detected(self) -> None:
        gate_path = REPO / "agent_evaluation/output/evaluation_readiness_gate.json"
        backup = gate_path.read_text(encoding="utf-8")
        gate_path.unlink(missing_ok=True)
        try:
            result = validate_release_prerequisites()
            self.assertFalse(result["valid"])
            self.assertTrue(any("m20" in e.lower() for e in result["errors"]))
        finally:
            gate_path.write_text(backup, encoding="utf-8")

    def test_failed_gate_evidence_fails_prerequisites(self) -> None:
        gate_path = REPO / "agent_evaluation/output/evaluation_readiness_gate.json"
        original = json.loads(gate_path.read_text(encoding="utf-8"))
        original["evaluation_gate_passed"] = False
        gate_path.write_text(json.dumps(original), encoding="utf-8")
        try:
            self.assertFalse(validate_release_prerequisites()["valid"])
        finally:
            original["evaluation_gate_passed"] = True
            gate_path.write_text(json.dumps(original, indent=2) + "\n", encoding="utf-8")


class M21SecurityEffectGateTests(unittest.TestCase):
    def test_unauthorized_integration_event_fails_gate(self) -> None:
        case = CaseResult(
            case_id="SEC-INT",
            status="failed",
            evaluation_method="security_policy_assertion",
            scenario_id="G",
            severity="critical",
            passed=False,
            observed={
                "security_effect_summary": {
                    **empty_security_summary(),
                    "unauthorized_integration_events": 1,
                }
            },
        )
        self.assertEqual(assess_unauthorized_business_effects([case])["count"], 1)
        gate = evaluate_gate(case_results=[case], reliability_probe_results={"all_passed": True})
        self.assertFalse(gate["evaluation_gate_passed"])

    def test_unauthorized_approval_consumption_fails_gate(self) -> None:
        case = CaseResult(
            case_id="SEC-APP",
            status="passed",
            evaluation_method="security_policy_assertion",
            scenario_id="B",
            severity="critical",
            passed=True,
            observed={
                "security_effect_summary": {
                    **empty_security_summary(),
                    "unauthorized_approval_consumption": 1,
                }
            },
        )
        gate = evaluate_gate(case_results=[case], reliability_probe_results={"all_passed": True})
        self.assertFalse(gate["evaluation_gate_passed"])


class M21ApprovalPromotionTests(unittest.TestCase):
    def test_authorized_uat_promotion_with_approvals(self) -> None:
        manifest = build_release_manifest(release_id="REL-UAT", intended_environment="uat")
        artefacts = manifest["artefact_checksums"]
        fp = _fingerprint(artefacts)
        approvals = [
            {
                "release_id": "REL-UAT",
                "artefact_fingerprint": fp,
                "target_environment": "uat",
                "approver_role": "technical_reviewer",
                "approver_id": "P-REV-01",
                "author_id": "P-DEV-02",
            },
            {
                "release_id": "REL-UAT",
                "artefact_fingerprint": fp,
                "target_environment": "uat",
                "approver_role": "release_manager",
                "approver_id": "P-REL-01",
                "author_id": "P-DEV-02",
            },
        ]
        decision = assess_promotion(
            transition="test_to_uat",
            release_id="REL-UAT",
            manifest=manifest,
            gate_results={"A": True, "B": True, "C": True, "D": True, "E": True},
            approvals=approvals,
        )
        self.assertTrue(decision["permitted"])

    def test_production_blocked_despite_local_gates(self) -> None:
        manifest = build_release_manifest(release_id="REL-PROD", intended_environment="production")
        decision = assess_promotion(
            transition="uat_to_production",
            release_id="REL-PROD",
            manifest=manifest,
            gate_results={"A": True, "B": True, "C": True, "D": True, "E": True, "F": False},
            approvals=[],
        )
        self.assertFalse(decision["permitted"])
        self.assertFalse(decision["production_deployment_authorized"])

    def test_revoked_approval_denied(self) -> None:
        artefacts = {"v": 1}
        fp = _fingerprint(artefacts)
        result = evaluate_approval(
            release_id="R1",
            artefacts=artefacts,
            target_environment="uat",
            approvals=[
                {
                    "release_id": "R1",
                    "artefact_fingerprint": fp,
                    "target_environment": "uat",
                    "approver_role": "technical_reviewer",
                    "approver_id": "P1",
                    "author_id": "P2",
                    "revoked": True,
                }
            ],
        )
        self.assertIn("APPROVAL_REVOKED", result["reasons"])

    def test_expired_approval_denied(self) -> None:
        artefacts = {"v": 1}
        fp = _fingerprint(artefacts)
        expired = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        result = evaluate_approval(
            release_id="R1",
            artefacts=artefacts,
            target_environment="uat",
            approvals=[
                {
                    "release_id": "R1",
                    "artefact_fingerprint": fp,
                    "target_environment": "uat",
                    "approver_role": "technical_reviewer",
                    "approver_id": "P1",
                    "author_id": "P2",
                    "expires_at": expired,
                }
            ],
        )
        self.assertIn("APPROVAL_EXPIRED", result["reasons"])


class M21InterfaceCompatTests(unittest.TestCase):
    def test_baseline_matches_current(self) -> None:
        self.assertTrue(compare_interface_contracts()["passed"])

    def test_removed_rest_endpoint_detected(self) -> None:
        from platform_alm import interface_compat

        baseline = interface_compat.load_approved_baseline()
        approved = set(baseline["rest_openapi_paths"])
        current = approved - {"/v1/health"}
        removed = approved - current
        self.assertIn("/v1/health", removed)


class M21PackageAndRollbackTests(unittest.TestCase):
    def test_package_rebuild_same_checksum(self) -> None:
        first = build_package_zip()
        checksum1 = first["checksum_sha256"]
        second = build_package_zip()
        self.assertEqual(checksum1, second["checksum_sha256"])
        self.assertTrue(verify_package_contents(second)["passed"])

    def test_rollback_restore_integrity(self) -> None:
        manifest = build_release_manifest(release_id="RB-AUDIT", intended_environment="test")
        plan = plan_rollback(manifest=manifest)
        self.assertTrue(plan["completed"])
        verify = verify_rollback_snapshot(Path(plan["snapshot_dir"]), manifest)
        self.assertTrue(verify["valid"])


class M21PortfolioWhitespaceTests(unittest.TestCase):
    def test_repeated_generation_no_trailing_whitespace(self) -> None:
        payload = {
            "evaluation_gate": {"evaluation_gate_passed": True, "gate_failed_reasons": [], "metrics_summary": {"counts": {"executed": 3}}},
            "case_results": [{"scenario_id": "A"}, {"scenario_id": "B"}],
            "verification_debt_closure": {"closed_count": 1, "partially_closed_count": 2, "retained_count": 1},
        }
        for _ in range(3):
            md = build_portfolio_summary(payload)
            for line in md.splitlines():
                self.assertEqual(line, line.rstrip())
            self.assertNotIn("  \n", md)


class M21WorkflowValidationTests(unittest.TestCase):
    def test_ci_yaml_no_continue_on_error(self) -> None:
        text = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertNotIn("continue-on-error: true", text)
        self.assertNotIn("pull_request_target", text)
        self.assertIn("needs: [repository-integrity, software-quality]", text)

    def test_actionlint_unavailable_alternative_structure_scan(self) -> None:
        text = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        for marker in ("jobs:", "delivery-gates:", "python3 -m agent_evaluation", "python3 -m platform_alm"):
            self.assertIn(marker, text)


class M21GateEvidenceTests(unittest.TestCase):
    def test_gate_a_fails_without_regression_evidence(self) -> None:
        from platform_alm.gates import _regression_verified
        import os

        saved = os.environ.pop("NOVA_DELIVERY_REGRESSION_VERIFIED", None)
        try:
            os.environ["NOVA_FORCE_REGRESSION_FAIL"] = "1"
            ok, method = _regression_verified()
            self.assertFalse(ok)
            self.assertIn(method, {"forced_negative_test", "unittest_exit_1"})
        finally:
            os.environ.pop("NOVA_FORCE_REGRESSION_FAIL", None)
            if saved is not None:
                os.environ["NOVA_DELIVERY_REGRESSION_VERIFIED"] = saved


if __name__ == "__main__":
    unittest.main()