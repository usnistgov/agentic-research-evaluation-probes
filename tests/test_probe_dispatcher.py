"""Regression tests for legacy/custom probe completion events."""

from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from models import BaseVerdict, ProbeResult, SectionResult  # noqa: E402
from probes import run_probes  # noqa: E402


def _verdict(verdict: str, score: float, rationale: str) -> BaseVerdict:
    return BaseVerdict(verdict=verdict, score=score, rationale=rationale)


async def _completion_event(
    verdicts: list[BaseVerdict],
    summary: dict | None = None,
) -> dict:
    events: list[tuple[str, dict]] = []

    async def run_legacy_probe(
        _section_result,
        _section_evidence,
        _context,
        on_progress=None,
    ) -> ProbeResult:
        return ProbeResult(
            probe_name="legacy_custom",
            section_title="Test section",
            verdicts=verdicts,
            mean_score=0.0,
            summary=summary or {},
        )

    async def collect(event_type: str, data: dict) -> None:
        events.append((event_type, data))

    section = SectionResult(section_title="Test section", content="No citations.")
    with patch("probes._PROBE_REGISTRY", [run_legacy_probe]):
        await run_probes(
            section,
            [],
            SimpleNamespace(),
            on_probe_event=collect,
        )

    return next(data for event_type, data in events if event_type == "probe_metric_complete")


class ProbeDispatcherLegacyFallbackTests(unittest.TestCase):
    def test_substantive_and_operational_failures_are_emitted_separately(self) -> None:
        event = asyncio.run(
            _completion_event(
                [
                    _verdict("NOT_SUPPORTED", 0.0, "Source does not support claim"),
                    _verdict("PARSE_ERROR", 0.0, "Judge call failed"),
                ]
            )
        )

        self.assertEqual(event["first_failure"]["verdict"], "NOT_SUPPORTED")
        self.assertEqual(
            event["first_operational_error"]["verdict"],
            "PARSE_ERROR",
        )

    def test_verdict_parse_error_makes_legacy_result_partial(self) -> None:
        event = asyncio.run(
            _completion_event(
                [
                    _verdict("SUPPORTED", 1.0, "Supported."),
                    _verdict("PARSE_ERROR", 0.0, "Judge call failed: rate limited"),
                ],
                {"num_citations_checked": 2},
            )
        )

        self.assertEqual(event["num_parse_error"], 1)
        self.assertEqual(event["num_citations_scored"], 1)
        self.assertEqual(event["score_coverage"], 0.5)
        self.assertEqual(event["score_status"], "partial")
        self.assertIsNone(event["first_failure"])
        self.assertEqual(
            event["first_operational_error"]["rationale"],
            "Judge call failed: rate limited",
        )

    def test_all_parse_errors_make_legacy_result_unavailable(self) -> None:
        event = asyncio.run(
            _completion_event(
                [
                    _verdict("PARSE_ERROR", 0.0, "Judge error one"),
                    _verdict("PARSE_ERROR", 0.0, "Judge error two"),
                ]
            )
        )

        self.assertEqual(event["num_citations_checked"], 2)
        self.assertEqual(event["num_citations_scored"], 0)
        self.assertEqual(event["num_parse_error"], 2)
        self.assertEqual(event["score_status"], "unavailable")

    def test_summary_parse_error_count_is_used_before_scored_fallback(self) -> None:
        event = asyncio.run(
            _completion_event(
                [
                    _verdict("SUPPORTED", 1.0, "Supported one."),
                    _verdict("SUPPORTED", 1.0, "Supported two."),
                ],
                {"num_citations_checked": 3, "num_parse_error": 1},
            )
        )

        self.assertEqual(event["num_citations_scored"], 2)
        self.assertEqual(event["score_coverage"], 2 / 3)
        self.assertEqual(event["score_status"], "partial")

    def test_empty_legacy_result_is_not_applicable(self) -> None:
        event = asyncio.run(_completion_event([]))

        self.assertEqual(event["num_citations_checked"], 0)
        self.assertEqual(event["num_citations_scored"], 0)
        self.assertEqual(event["num_parse_error"], 0)
        self.assertEqual(event["score_status"], "not_applicable")
        self.assertIsNone(event["first_operational_error"])


if __name__ == "__main__":
    unittest.main()
