"""Tests for failure-aware evaluation-probe aggregation."""

from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from models import (  # noqa: E402
    BaseVerdict,
    CitationVerdict,
    Finding,
    SectionResult,
)
from probes._aggregate import aggregate_probe_scores  # noqa: E402
from probes.faithfulness import run_citation_faithfulness_probe  # noqa: E402


def _verdict(verdict: str, score: float) -> BaseVerdict:
    return BaseVerdict(verdict=verdict, score=score, rationale="test")


class AggregateProbeScoresTests(unittest.TestCase):
    def test_complete_result_scores_all_verdicts(self) -> None:
        mean_score, summary = aggregate_probe_scores(
            [_verdict("SUPPORTED", 1.0), _verdict("NOT_SUPPORTED", 0.0)]
        )

        self.assertEqual(mean_score, 0.5)
        self.assertEqual(summary["num_citations_checked"], 2)
        self.assertEqual(summary["num_citations_scored"], 2)
        self.assertEqual(summary["num_parse_error"], 0)
        self.assertEqual(summary["score_coverage"], 1.0)
        self.assertEqual(summary["score_status"], "complete")

    def test_parse_error_is_excluded_from_mean(self) -> None:
        mean_score, summary = aggregate_probe_scores(
            [
                _verdict("SUPPORTED", 1.0),
                _verdict("NOT_SUPPORTED", 0.0),
                _verdict("PARSE_ERROR", 0.0),
            ]
        )

        self.assertEqual(mean_score, 0.5)
        self.assertEqual(summary["num_citations_checked"], 3)
        self.assertEqual(summary["num_citations_scored"], 2)
        self.assertEqual(summary["num_parse_error"], 1)
        self.assertAlmostEqual(summary["score_coverage"], 2 / 3)
        self.assertEqual(summary["score_status"], "partial")

    def test_all_parse_errors_are_unavailable_not_negative(self) -> None:
        mean_score, summary = aggregate_probe_scores(
            [_verdict("PARSE_ERROR", 0.0), _verdict("PARSE_ERROR", 0.0)]
        )

        # The numeric fallback preserves ProbeResult's existing float schema.
        self.assertEqual(mean_score, 0.0)
        self.assertEqual(summary["num_citations_scored"], 0)
        self.assertEqual(summary["num_parse_error"], 2)
        self.assertEqual(summary["score_coverage"], 0.0)
        self.assertEqual(summary["score_status"], "unavailable")

    def test_not_found_remains_a_scorable_audit_failure(self) -> None:
        mean_score, summary = aggregate_probe_scores([_verdict("NOT_FOUND", 0.0)])

        self.assertEqual(mean_score, 0.0)
        self.assertEqual(summary["num_citations_scored"], 1)
        self.assertEqual(summary["num_parse_error"], 0)
        self.assertEqual(summary["score_status"], "complete")

    def test_empty_result_is_not_applicable(self) -> None:
        mean_score, summary = aggregate_probe_scores([])

        self.assertEqual(mean_score, 0.0)
        self.assertEqual(summary["num_citations_checked"], 0)
        self.assertEqual(summary["num_citations_scored"], 0)
        self.assertEqual(summary["num_parse_error"], 0)
        self.assertEqual(summary["score_coverage"], 0.0)
        self.assertEqual(summary["score_status"], "not_applicable")

    def test_faithfulness_does_not_count_parse_error_as_not_supported(self) -> None:
        section = SectionResult(
            section_title="Test",
            content="A grounded claim [^1].",
        )
        finding = Finding(
            citation_id=1,
            chunk_id="chunk-1",
            source_file="source.md",
            text="Supporting source text.",
        )
        context = SimpleNamespace(state=SimpleNamespace(evidence=[finding]))

        async def return_parse_error(*_args, **_kwargs) -> CitationVerdict:
            return CitationVerdict(
                citation_id=1,
                citing_sentence="A grounded claim.",
                source_chunk_text=finding.text,
                source_file=finding.source_file,
                source_heading="",
                verdict="PARSE_ERROR",
                score=0.0,
                rationale="Judge call failed: test",
            )

        with patch(
            "probes.faithfulness._judge_citation",
            new=return_parse_error,
        ):
            result = asyncio.run(
                run_citation_faithfulness_probe(section, [finding], context)
            )

        self.assertEqual(result.mean_score, 0.0)
        self.assertEqual(result.summary["num_not_supported"], 0)
        self.assertEqual(result.summary["num_citations_scored"], 0)
        self.assertEqual(result.summary["num_parse_error"], 1)
        self.assertEqual(result.summary["score_status"], "unavailable")


if __name__ == "__main__":
    unittest.main()
