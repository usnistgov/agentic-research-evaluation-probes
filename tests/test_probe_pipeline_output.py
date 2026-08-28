"""Tests for status-aware verbose probe output."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from probes._reporting import format_probe_result_for_console  # noqa: E402


class ProbePipelineOutputTests(unittest.TestCase):
    def test_unavailable_result_does_not_print_numeric_mean(self) -> None:
        text = format_probe_result_for_console(
            "citation_faithfulness",
            {
                "mean_score": 0.0,
                "verdicts": [
                    {"verdict": "PARSE_ERROR", "score": 0.0, "rationale": "error"}
                ],
                "summary": {},
            },
        )

        self.assertIn("score unavailable", text)
        self.assertNotIn("mean=", text)

    def test_not_applicable_result_does_not_print_numeric_mean(self) -> None:
        text = format_probe_result_for_console(
            "citation_faithfulness",
            {"mean_score": 0.0, "verdicts": [], "summary": {}},
        )

        self.assertIn("not applicable", text)
        self.assertNotIn("mean=", text)

    def test_partial_result_prints_coverage_and_errors(self) -> None:
        text = format_probe_result_for_console(
            "citation_faithfulness",
            {
                "mean_score": 1.0,
                "verdicts": [
                    {"verdict": "SUPPORTED", "score": 1.0, "rationale": "ok"},
                    {"verdict": "PARSE_ERROR", "score": 0.0, "rationale": "error"},
                ],
                "summary": {},
            },
        )

        self.assertIn("mean=1.00", text)
        self.assertIn("1/2 scored", text)
        self.assertIn("50% coverage", text)
        self.assertIn("1 judge error", text)


if __name__ == "__main__":
    unittest.main()
