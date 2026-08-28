"""Presentation helpers for evaluation-probe results."""

from __future__ import annotations

from probes._aggregate import derive_probe_score_metadata


def format_probe_result_for_console(probe_name: str, probe_result: dict) -> str:
    """Format a probe score without presenting unavailable values as zero."""
    score_metadata = derive_probe_score_metadata(
        probe_result.get("verdicts", []),
        probe_result.get("summary", {}),
    )
    checked = score_metadata["num_citations_checked"]
    scored = score_metadata["num_citations_scored"]
    errors = score_metadata["num_parse_error"]
    coverage = score_metadata["score_coverage"]
    status = score_metadata["score_status"]
    mean_score = probe_result.get("mean_score", 0.0)
    error_label = f"{errors} judge error{'' if errors == 1 else 's'}"

    if status == "not_applicable":
        return f"{probe_name}: not applicable (no citations checked)"
    if status == "unavailable":
        return (
            f"{probe_name}: score unavailable "
            f"({scored}/{checked} scored; {error_label})"
        )
    if status == "partial":
        return (
            f"{probe_name}: mean={mean_score:.2f} "
            f"({scored}/{checked} scored, {coverage:.0%} coverage; "
            f"{error_label})"
        )
    return f"{probe_name}: {checked} citations checked; mean={mean_score:.2f}"
