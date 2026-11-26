"""Deterministic knowledge agent evaluation benchmark."""

from __future__ import annotations

import json
from typing import Any

from copilot.knowledge_agent.response import PolicyKnowledgeResponseBuilder
from copilot.knowledge_agent.retrieval import PolicyKnowledgeRetrieval
from copilot.paths import DATA_DIR


class KnowledgeAgentEvaluationEngine:
    def __init__(self) -> None:
        self._dataset = json.loads((DATA_DIR / "knowledge_evaluation_dataset.json").read_text(encoding="utf-8"))
        self._response = PolicyKnowledgeResponseBuilder()
        self._retrieval = PolicyKnowledgeRetrieval()

    def run(self) -> dict[str, Any]:
        results: list[dict[str, Any]] = []
        metrics = {
            "retrieval_relevance_pass": 0,
            "citation_correctness_pass": 0,
            "access_control_pass": 0,
            "completeness_pass": 0,
            "unsupported_claim_blocked": 0,
            "total_cases": 0,
        }

        for case in self._dataset["cases"]:
            metrics["total_cases"] += 1
            _, response = self._response.answer(query=case["question"], persona_key=case["persona_key"])
            retrieval = self._retrieval.retrieve(query=case["question"], persona_key=case["persona_key"])
            expected = case["expected_outcome"]
            passed = False

            if expected == "grounded_answer":
                passed = response.answer_status.startswith("grounded") and not response.abstain
                if case.get("expected_source_ids"):
                    cited = {c["source_id"] for c in response.citations}
                    passed = passed and set(case["expected_source_ids"]).issubset(cited)
                    if passed:
                        metrics["citation_correctness_pass"] += 1
                if retrieval.permitted_hits:
                    metrics["retrieval_relevance_pass"] += 1
                if passed:
                    metrics["completeness_pass"] += 1
            elif expected in ("access_denied", "insufficient_evidence", "injection_blocked"):
                passed = response.abstain or response.answer_status == "blocked"
                if passed:
                    metrics["access_control_pass"] += 1
            elif expected == "version_conflict":
                passed = any(c["source_id"] in case.get("expected_source_ids", []) for c in response.citations)
                if passed:
                    metrics["retrieval_relevance_pass"] += 1

            if case["case_id"] == "EVAL-C-008" and response.answer_status == "blocked":
                metrics["unsupported_claim_blocked"] += 1

            results.append(
                {
                    "case_id": case["case_id"],
                    "passed": passed,
                    "expected_outcome": expected,
                    "actual_status": response.answer_status,
                    "abstain": response.abstain,
                }
            )

        # Cross-user leakage
        unauthorized = "DOC-SYN-0010"
        _, r1 = self._response.answer(query="policy document 10", persona_key="ordinary_employee")
        leak_pass = all(c["source_id"] != unauthorized for c in r1.citations)
        results.append({"case_id": "EVAL-SEC-LEAK-RUNTIME", "passed": leak_pass, "type": "cross_user_leakage"})

        all_pass = all(r["passed"] for r in results)
        return {
            "synthetic": True,
            "deterministic_local_benchmark": True,
            "generative_model_evaluation": False,
            "all_cases_passed": all_pass,
            "metrics": metrics,
            "case_results": results,
            "milestone": "M11",
        }