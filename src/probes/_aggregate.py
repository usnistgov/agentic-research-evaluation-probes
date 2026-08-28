"""Shared aggregation helpers for evaluation-probe verdicts."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from models import BaseVerdict


_OPERATIONAL_ERROR_VERDICTS = frozenset({"PARSE_ERROR"})


def _verdict_name(verdict: BaseVerdict | Mapping[str, object]) -> str:
    """Return a verdict name from either a model or its serialized form."""
    if isinstance(verdict, Mapping):
        return str(verdict.get("verdict", ""))
    return verdict.verdict


def derive_probe_score_metadata(
    verdicts: Iterable[BaseVerdict | Mapping[str, object]],
    summary: Mapping[str, object] | None = None,
) -> dict[str, int | float | str]:
    """Derive consistent score-coverage metadata for current or legacy probes.

    New probes publish these fields in their summary.  Legacy or custom probes
    may publish only ``num_citations_checked`` (or no counts at all), so derive
    parse errors from the verdict audit trail before inferring the scored count.
    Status and coverage are always derived from the resulting counts so callers
    do not accidentally present an unavailable score as a completed zero.
    """
    all_verdicts = list(verdicts)
    summary = summary or {}

    observed_errors = sum(
        _verdict_name(verdict) in _OPERATIONAL_ERROR_VERDICTS
        for verdict in all_verdicts
    )
    num_errors = int(summary.get("num_parse_error", observed_errors))
    num_checked = int(summary.get("num_citations_checked", len(all_verdicts)))
    num_scored = int(
        summary.get("num_citations_scored", max(num_checked - num_errors, 0))
    )

    # Guard presentation metadata against malformed negative custom summaries.
    num_errors = max(num_errors, 0)
    num_checked = max(num_checked, 0)
    num_scored = max(min(num_scored, num_checked), 0)

    if num_checked == 0:
        score_status = "not_applicable"
    elif num_scored == 0:
        score_status = "unavailable"
    elif num_errors or num_scored < num_checked:
        score_status = "partial"
    else:
        score_status = "complete"

    coverage = num_scored / num_checked if num_checked else 0.0
    return {
        "num_citations_checked": num_checked,
        "num_citations_scored": num_scored,
        "num_parse_error": num_errors,
        "score_coverage": coverage,
        "score_status": score_status,
    }


def aggregate_probe_scores(
    verdicts: Iterable[BaseVerdict],
) -> tuple[float, dict[str, int | float | str]]:
    """Aggregate scorable verdicts without treating judge errors as failures.

    ``PARSE_ERROR`` records describe an unavailable judge result, not a
    substantive finding about citation quality.  They remain in the audit trail
    and are reported through explicit counts and status, but they do not enter
    the scored mean.

    The float return value remains ``0.0`` when no verdict can be scored so the
    existing ``ProbeResult.mean_score`` type stays backward compatible.  In
    that case callers must use ``score_status`` (``unavailable`` or
    ``not_applicable``) before interpreting the numeric value.
    """
    all_verdicts = list(verdicts)
    scored_verdicts = [
        verdict
        for verdict in all_verdicts
        if verdict.verdict not in _OPERATIONAL_ERROR_VERDICTS
    ]

    mean_score = (
        sum(verdict.score for verdict in scored_verdicts) / len(scored_verdicts)
        if scored_verdicts
        else 0.0
    )
    return mean_score, derive_probe_score_metadata(all_verdicts)
