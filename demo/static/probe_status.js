"use strict";

/** Build the visual state for a completed probe metric. */
function probeMetricPresentation(scoreStatus, checked, scored, parseErrors) {
  const countsAvailable = checked != null && scored != null && parseErrors != null;
  const safeChecked = Math.max(Number(checked) || 0, 0);
  const safeErrors = Math.max(Number(parseErrors) || 0, 0);
  const safeScored = Math.max(
    Math.min(
      scored == null ? safeChecked - safeErrors : Number(scored) || 0,
      safeChecked,
    ),
    0,
  );

  let derivedStatus;
  if (safeChecked === 0) {
    derivedStatus = "not_applicable";
  } else if (safeScored === 0) {
    derivedStatus = "unavailable";
  } else if (safeErrors > 0 || safeScored < safeChecked) {
    derivedStatus = "partial";
  } else {
    derivedStatus = "complete";
  }

  // Prefer count-derived state so stale or custom event labels cannot display
  // an unavailable result as a successful completion.  Fall back to the
  // explicit status for older events that do not carry all three counts.
  const validStatuses = ["complete", "partial", "unavailable", "not_applicable"];
  const status = countsAvailable
    ? derivedStatus
    : validStatuses.includes(scoreStatus) ? scoreStatus : derivedStatus;
  const className = status === "complete" ? "completed" : status.replace("_", "-");
  let countText;
  if (!countsAvailable) {
    countText = status.replace("_", " ");
  } else if (status === "not_applicable") {
    countText = "not applicable";
  } else {
    countText = `${safeScored}/${safeChecked} scored`;
  }
  if (countsAvailable && safeErrors > 0) {
    countText += ` · ${safeErrors} judge error${safeErrors === 1 ? "" : "s"}`;
  }

  return {
    status,
    className,
    countText,
    showScore: status === "complete" || status === "partial",
  };
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { probeMetricPresentation };
}
