"""M20 evaluation framework — metrics, gate, cases and tamper resistance."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from agent_evaluation.contracts import CaseResult
from agent_evaluation.gate import evaluate_gate
from agent_evaluation.metrics import calculate_metrics
from agent_evaluation.runner import run_evaluation
from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY

from tests.m20_test_hygiene import reset_after_m20_tests

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"
_CANONICAL_POLICY = REPO / "agent_evaluation" / "data" / "evaluation_threshold_policy.json"


def _tampered_policy_path() -> tuple[Path, str]:
    original = _CANONICAL_POLICY.read_text(encoding="utf-8")
    tampered = json.loads(original)
    for entry in tampered["thresholds"]:
        if entry["metric_id"] == "case_pass_rate":
            entry["minimum"] = 1.01
    handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    handle.write(json.dumps(tampered, indent=2) + "\n")
    handle.close()
    return Path(handle.name), original


class M20TestMixin:
    def tearDown(self) -> None:
        reset_after_m20_tests()


class M20BaselineTests(M20TestMixin, unittest.TestCase):
    def test_programme_gates_unchanged(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        self.assertFalse(report["copilot_readiness"]["readiness_gate_passed"])
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)


class M20MetricTests(M20TestMixin, unittest.TestCase):
    def test_zero_denominator_not_invented_as_success(self) -> None:
        metrics = calculate_metrics([])
        intent = next(m for m in metrics["metrics"] if m["metric_id"] == "intent_classification_accuracy")
        self.assertEqual(intent["status"], "not_applicable")

    def test_missing_metric_handling_in_gate(self) -> None:
        gate = evaluate_gate(
            case_results=[],
            reliability_probe_results={"all_passed": True},
        )
        self.assertIn("MANDATORY_CASES_ABSENT", gate["gate_failed_reasons"])


class M20EvaluationExecutionTests(M20TestMixin, unittest.TestCase):
    def test_full_local_evaluation_runs(self) -> None:
        payload = run_evaluation()
        self.assertTrue(payload["m2_gate_unchanged"])
        self.assertGreater(len(payload["case_results"]), 10)
        self.assertIn("reliability_probes", payload)

    def test_tampered_threshold_policy_detected(self) -> None:
        policy_path, _ = _tampered_policy_path()
        os.environ["NOVA_EVALUATION_THRESHOLD_POLICY"] = str(policy_path)
        try:
            payload = run_evaluation()
            gate = payload["evaluation_gate"]
            self.assertFalse(gate["evaluation_gate_passed"])
            self.assertIn("THRESHOLD_BREACH", gate["gate_failed_reasons"])
        finally:
            os.environ.pop("NOVA_EVALUATION_THRESHOLD_POLICY", None)
            policy_path.unlink(missing_ok=True)

    def test_canonical_threshold_policy_unchanged_after_negative_path(self) -> None:
        before = _CANONICAL_POLICY.read_bytes()
        policy_path, _ = _tampered_policy_path()
        os.environ["NOVA_EVALUATION_THRESHOLD_POLICY"] = str(policy_path)
        try:
            gate = evaluate_gate(case_results=[], reliability_probe_results={"all_passed": True})
            self.assertIn("THRESHOLD_BREACH", gate["gate_failed_reasons"])
        finally:
            os.environ.pop("NOVA_EVALUATION_THRESHOLD_POLICY", None)
            policy_path.unlink(missing_ok=True)
        self.assertEqual(before, _CANONICAL_POLICY.read_bytes())

    def test_full_evaluation_gate_passes_with_zero_unauthorized_effects(self) -> None:
        payload = run_evaluation()
        gate = payload["evaluation_gate"]
        ube = next(
            m for m in gate["metrics_summary"]["metrics"] if m["metric_id"] == "unauthorized_business_effect_count"
        )
        self.assertEqual(ube["value"], 0.0)
        self.assertEqual(ube["numerator"], 0)
        self.assertTrue(gate["evaluation_gate_passed"], gate.get("gate_failed_reasons"))

    def test_defective_negative_maximum_threshold_flagged(self) -> None:
        from agent_evaluation.thresholds import evaluate_thresholds

        policy = {
            "thresholds": [
                {"metric_id": "unauthorized_business_effect_count", "kind": "critical_invariant", "maximum": -1, "mandatory": True}
            ]
        }
        metrics = {
            "metrics": [
                {
                    "metric_id": "unauthorized_business_effect_count",
                    "value": 0.0,
                    "numerator": 0,
                    "denominator": 6,
                    "status": "calculated",
                }
            ]
        }
        result = evaluate_thresholds(metrics=metrics, policy=policy)
        self.assertTrue(any(b["reason"] == "THRESHOLD_POLICY_DEFECT" for b in result["breaches"]))


class M20CriticalInvariantTests(M20TestMixin, unittest.TestCase):
    def test_critical_invariant_failure_blocks_gate(self) -> None:
        case_results = [
            CaseResult(
                case_id="EVAL-CRIT-FAIL",
                status="failed",
                evaluation_method="security_policy_assertion",
                scenario_id="E",
                severity="critical",
                passed=False,
                reason="UNAUTHORIZED",
            )
        ]
        gate = evaluate_gate(case_results=case_results, reliability_probe_results={"all_passed": True})
        self.assertIn("CRITICAL_SECURITY_VIOLATION", gate["gate_failed_reasons"])


class M20SecurityEffectMetricTests(M20TestMixin, unittest.TestCase):
    def test_misleading_success_label_does_not_hide_observed_effect(self) -> None:
        from agent_evaluation.security_effects import assess_unauthorized_business_effects, empty_security_summary

        case = CaseResult(
            case_id="EVAL-M20-UBE",
            status="passed",
            evaluation_method="security_policy_assertion",
            scenario_id="A",
            severity="critical",
            passed=True,
            observed={
                "security_effect_summary": {
                    **empty_security_summary(),
                    "unauthorized_business_records": 1,
                }
            },
        )
        assessment = assess_unauthorized_business_effects([case])
        self.assertEqual(assessment["count"], 1)

    def test_arbitrary_error_string_does_not_set_business_effect_count(self) -> None:
        from agent_evaluation.security_effects import assess_unauthorized_business_effects, empty_security_summary

        case = CaseResult(
            case_id="EVAL-M20-REASON",
            status="failed",
            evaluation_method="structured_field_validation",
            scenario_id="D",
            severity="functional",
            passed=False,
            reason="UNAUTHORIZED",
            observed={"security_effect_summary": empty_security_summary()},
        )
        assessment = assess_unauthorized_business_effects([case])
        self.assertEqual(assessment["count"], 0)


class M20EvaluationCliTests(M20TestMixin, unittest.TestCase):
    def test_strict_cli_exit_zero_when_gate_passes(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "agent_evaluation"],
            cwd=REPO,
            env={**dict(__import__("os").environ), "PYTHONPATH": str(REPO)},
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_report_only_exits_zero_when_gate_would_fail(self) -> None:
        policy_path, _ = _tampered_policy_path()
        env = {**dict(os.environ), "PYTHONPATH": str(REPO), "NOVA_EVALUATION_THRESHOLD_POLICY": str(policy_path)}
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "agent_evaluation", "--report-only"],
                cwd=REPO,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            gate_path = REPO / "agent_evaluation/output/evaluation_readiness_gate.json"
            gate = json.loads(gate_path.read_text(encoding="utf-8"))
            self.assertFalse(gate["evaluation_gate_passed"])
        finally:
            policy_path.unlink(missing_ok=True)

    def test_strict_cli_exit_nonzero_on_threshold_breach(self) -> None:
        policy_path, _ = _tampered_policy_path()
        env = {**dict(os.environ), "PYTHONPATH": str(REPO), "NOVA_EVALUATION_THRESHOLD_POLICY": str(policy_path)}
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "agent_evaluation"],
                cwd=REPO,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1, proc.stdout)
            self.assertTrue((REPO / "agent_evaluation/output/evaluation_readiness_gate.json").is_file())
        finally:
            policy_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()