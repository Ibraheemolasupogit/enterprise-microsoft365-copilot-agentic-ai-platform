"""Regression tests for Markdown generator EOF integrity."""

from __future__ import annotations

import unittest
from pathlib import Path

from agent_evaluation.markdown import render_markdown
from business_transformation.financial import build_financial_bundle
from business_transformation.markdown import render_executive_business_case
from enterprise_operations.markdown import render_gap_assessment_md

REPO = Path(__file__).resolve().parents[1]


class M24MarkdownGeneratorTests(unittest.TestCase):
    def test_render_markdown_eof(self) -> None:
        out = render_markdown(["# Title", "", "body", "  ", ""])
        self.assertTrue(out.endswith("\n"))
        self.assertFalse(out.endswith("\n\n"))
        self.assertNotIn("  \n", out)

    def test_business_transformation_executive_case_eof(self) -> None:
        bundle = build_financial_bundle()
        doc = json.loads((REPO / "business_transformation/data/executive_business_case.json").read_text())
        gate = {"decisions": {"business_case_completeness": True, "actual_pilot_authorization": False, "enterprise_rollout_authorization": False}}
        text = render_executive_business_case(doc, bundle, gate)
        self.assertTrue(text.endswith("\n"))
        self.assertFalse(text.endswith("\n\n"))

    def test_enterprise_operations_gap_md_eof(self) -> None:
        gap = {"summary": {"telemetry_sources_catalogued": 1, "actually_emitted_locally": 1, "persisted_evidence_sources": 1, "documented_gaps": ["test"]}, "preserved_mechanisms": []}
        text = render_gap_assessment_md(gap)
        self.assertTrue(text.endswith("\n"))
        self.assertFalse(text.endswith("\n\n"))


import json

if __name__ == "__main__":
    unittest.main()