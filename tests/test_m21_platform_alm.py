"""M21 platform ALM — delivery gates, configuration, manifest and approval."""

from __future__ import annotations

import json
import multiprocessing
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from agent_evaluation.contracts import CaseResult
from agent_evaluation.markdown import render_markdown
from agent_evaluation.metrics import calculate_metrics
from agent_evaluation.portfolio_summary import build_portfolio_summary
from agent_evaluation.security_effects import assess_unauthorized_business_effects, empty_security_summary
from multi_agent.orchestration.engine import MultiAgentOrchestrator
from platform_alm.approval import evaluate_approval
from platform_alm.env_config import validate_environment
from platform_alm.isolation import isolated_delivery_worker
from platform_alm.promotion import assess_promotion
from platform_alm.release_manifest import build_release_manifest, validate_manifest
from platform_alm.rollback import plan_rollback, verify_rollback_snapshot

REPO = Path(__file__).resolve().parents[1]


class M21MarkdownTests(unittest.TestCase):
    def test_render_markdown_strips_trailing_whitespace(self) -> None:
        md = render_markdown(["line with trailing spaces   ", "", "ok"])
        self.assertNotIn("   \n", md)
        self.assertTrue(md.endswith("\n"))


class M21SecurityMetricTests(unittest.TestCase):
    def test_unauthorized_persisted_effect_counts_from_observed(self) -> None:
        case = CaseResult(
            case_id="EVAL-SEC-OBS",
            status="failed",
            evaluation_method="security_policy_assertion",
            scenario_id="A",
            severity="critical",
            passed=False,
            observed={
                "security_effect_summary": {
                    **empty_security_summary(),
                    "unauthorized_business_records": 1,
                }
            },
        )
        assessment = assess_unauthorized_business_effects([case])
        self.assertEqual(assessment["count"], 1)
        metrics = calculate_metrics([case])
        ube = next(m for m in metrics["metrics"] if m["metric_id"] == "unauthorized_business_effect_count")
        self.assertEqual(ube["numerator"], 1)

    def test_reason_string_does_not_drive_count(self) -> None:
        case = CaseResult(
            case_id="EVAL-SEC-MSG",
            status="failed",
            evaluation_method="deterministic_exact_match",
            scenario_id="E",
            severity="functional",
            passed=False,
            reason="UNAUTHORIZED BUSINESS EFFECT",
            observed={},
        )
        assessment = assess_unauthorized_business_effects([case])
        self.assertEqual(assessment["count"], 0)

    def test_missing_transaction_evidence_fails_assessment(self) -> None:
        case = CaseResult(
            case_id="EVAL-SEC-MISSING",
            status="passed",
            evaluation_method="security_policy_assertion",
            scenario_id="A",
            severity="critical",
            passed=True,
            observed={"errors": []},
        )
        assessment = assess_unauthorized_business_effects([case])
        self.assertGreater(assessment["missing_mandatory_evidence_cases"], 0)


class M21EvaluationCliTests(unittest.TestCase):
    def test_strict_cli_exit_2_on_missing_dataset(self) -> None:
        dataset = REPO / "agent_evaluation" / "data" / "golden_evaluation_dataset.json"
        backup = REPO / "agent_evaluation" / "runtime" / "golden_backup_m21.json"
        backup.parent.mkdir(parents=True, exist_ok=True)
        if dataset.exists():
            dataset.rename(backup)
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "agent_evaluation"],
                cwd=REPO,
                env={**dict(os.environ), "PYTHONPATH": str(REPO)},
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 2, proc.stdout or proc.stderr)
        finally:
            if backup.exists():
                backup.rename(dataset)


class M21EnvironmentConfigTests(unittest.TestCase):
    def test_production_fixture_credentials_rejected(self) -> None:
        result = validate_environment("production")
        self.assertFalse(result["valid"])
        self.assertTrue(any("PRODUCTION_FIXTURE" in e for e in result["errors"]))


class M21ReleaseManifestTests(unittest.TestCase):
    def test_tampered_manifest_checksum_rejected(self) -> None:
        manifest = build_release_manifest(release_id="TEST-M21", intended_environment="test")
        first_key = next(iter(manifest["artefact_checksums"]))
        manifest["artefact_checksums"][first_key] = "0" * 64
        result = validate_manifest(manifest)
        self.assertFalse(result["valid"])


class M21ApprovalTests(unittest.TestCase):
    def test_missing_approval_denied(self) -> None:
        decision = evaluate_approval(
            release_id="REL-1",
            artefacts={"a": 1},
            approvals=[],
            target_environment="uat",
        )
        self.assertFalse(decision["approved"])
        self.assertIn("MISSING_APPROVAL", decision["reasons"])

    def test_approval_bound_to_different_artefact_denied(self) -> None:
        artefacts = {"version": "1.0.0"}
        decision = evaluate_approval(
            release_id="REL-1",
            artefacts=artefacts,
            approvals=[
                {
                    "release_id": "REL-1",
                    "artefact_fingerprint": "deadbeef",
                    "target_environment": "uat",
                    "approver_role": "technical_reviewer",
                    "approver_id": "P-REV-01",
                    "author_id": "P-DEV-02",
                }
            ],
            target_environment="uat",
        )
        self.assertIn("APPROVAL_ARTEFACT_MISMATCH", decision["reasons"])


class M21PromotionTests(unittest.TestCase):
    def test_production_promotion_fails_closed(self) -> None:
        manifest = build_release_manifest(release_id="REL-PROD", intended_environment="production")
        decision = assess_promotion(
            transition="uat_to_production",
            release_id="REL-PROD",
            manifest=manifest,
            gate_results={"A": True, "B": True, "C": True, "D": True, "E": True},
            approvals=[],
        )
        self.assertFalse(decision["permitted"])
        self.assertFalse(decision["production_deployment_authorized"])


class M21RollbackTests(unittest.TestCase):
    def test_local_rollback_snapshot_matches_manifest(self) -> None:
        manifest = build_release_manifest(release_id="REL-RB", intended_environment="test")
        plan = plan_rollback(manifest=manifest)
        self.assertTrue(plan["completed"])
        verify = verify_rollback_snapshot(Path(plan["snapshot_dir"]), manifest)
        self.assertTrue(verify["valid"])


class M21PortfolioGeneratorTests(unittest.TestCase):
    def test_portfolio_summary_generator_no_trailing_spaces(self) -> None:
        payload = {
            "evaluation_gate": {"evaluation_gate_passed": True, "gate_failed_reasons": [], "metrics_summary": {"counts": {"executed": 1}}},
            "case_results": [{"scenario_id": "A"}],
            "verification_debt_closure": {"closed_count": 1, "partially_closed_count": 0, "retained_count": 0},
        }
        md = build_portfolio_summary(payload)
        for line in md.splitlines():
            self.assertEqual(line, line.rstrip())


def _delivery_worker(label: str) -> str:
    with isolated_delivery_worker(worker_id=label):
        return os.environ.get("NOVA_INTEGRATION_WORKFLOW_DB", "")


class M21A2ADuplicateDelegationTests(unittest.TestCase):
    def test_duplicate_delegation_suppressed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            orch = MultiAgentOrchestrator(Path(tmp) / "dup.db")
            orch.reset()
            idem = "IDEM-M21-DUP-001"
            orch._db.create_orchestration(
                orchestration_id="ORCH-DUP-1",
                correlation_id="CORR-DUP-1",
                initiating_employee_id="STAFF-SYN-00007",
                coordinating_agent_id=orch.COORDINATOR_ID,
                plan={"phases": []},
            )
            first = orch.exercise_duplicate_suppression(
                orchestration_id="ORCH-DUP-1",
                initiating_employee_id="STAFF-SYN-00007",
                correlation_id="CORR-DUP-1",
                idempotency_key=idem,
            )
            second = orch.exercise_duplicate_suppression(
                orchestration_id="ORCH-DUP-1",
                initiating_employee_id="STAFF-SYN-00007",
                correlation_id="CORR-DUP-1",
                idempotency_key=idem,
            )
            self.assertFalse(first["duplicate_suppressed"])
            self.assertTrue(second["duplicate_suppressed"])


class M21RuntimeIsolationTests(unittest.TestCase):
    def test_concurrent_delivery_workers_isolated_paths(self) -> None:
        ctx = multiprocessing.get_context("spawn")
        with ctx.Pool(processes=2) as pool:
            paths = pool.map(_delivery_worker, ("D1", "D2"))
        self.assertNotEqual(paths[0], paths[1])


if __name__ == "__main__":
    unittest.main()