"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");

const { probeMetricPresentation } = require("../demo/static/probe_status.js");

test("complete probe uses the successful completed state", () => {
  const result = probeMetricPresentation("complete", 2, 2, 0);

  assert.equal(result.className, "completed");
  assert.equal(result.showScore, true);
  assert.equal(result.countText, "2/2 scored");
});

test("partial probe exposes score coverage and judge errors", () => {
  const result = probeMetricPresentation("partial", 3, 2, 1);

  assert.equal(result.className, "partial");
  assert.equal(result.showScore, true);
  assert.equal(result.countText, "2/3 scored · 1 judge error");
});

test("unavailable probe does not use completed state or show a score", () => {
  const result = probeMetricPresentation("unavailable", 2, 0, 2);

  assert.equal(result.className, "unavailable");
  assert.equal(result.showScore, false);
  assert.equal(result.countText, "0/2 scored · 2 judge errors");
});

test("empty probe is explicitly not applicable", () => {
  const result = probeMetricPresentation("not_applicable", 0, 0, 0);

  assert.equal(result.className, "not-applicable");
  assert.equal(result.showScore, false);
  assert.equal(result.countText, "not applicable");
});

test("explicit status supports legacy events without count metadata", () => {
  const result = probeMetricPresentation("unavailable", null, null, null);

  assert.equal(result.className, "unavailable");
  assert.equal(result.showScore, false);
  assert.equal(result.countText, "unavailable");
});
