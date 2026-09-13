# Proposed fourth measurement dimension: execution integrity

## Reproduction of issue #1

The repository's supported local-corpus workflow is `python example.py`, and its
implemented probes are exactly faithfulness, completeness, and sufficiency. A
run's `context_state.json` records findings, report sections, citations, and
probe results, but does not score whether the agent followed admissibility
conditions or whether the execution trace is complete enough to audit. This
reproduces the gap described in issue #1 without requiring an external corpus
or an unsupported input.

Evidence checked at revision `1395538ae32e49477bcf5f57f54ba4b01ed24f6a`:

- `README.md` documents the three probes and the local Markdown corpus input.
- `src/probes/` contains `faithfulness.py`, `completeness.py`, and
  `sufficiency.py`; no execution-condition probe exists.
- `README.md` describes `context_state.json` as an audit trail for outputs and
  probe results, not as a scored execution record.

## Dimension and falsifiable score

**Execution integrity (EI)** measures whether a run's recorded actions satisfy
the declared execution contract. It is one dimension, distinct from the
quality of a cited answer.

For a run, publish a manifest containing: ordered tool/action events, input
and output hashes, declared admissibility predicates, predicate results,
termination reason, and missing-event markers. An independent checker computes

`EI = valid_required_events / (required_events + missing_or_invalid_events)`.

The score is falsifiable: any required event with a mismatched hash, an
undeclared action, a failed admissibility predicate, or an unaccounted gap is a
failure. Report the numerator, denominator, and each failure reason; never
convert a missing trace into a pass. A run is not comparable across systems
unless the same contract, event schema, and checker version are used.

## Methodology limits

EI measures conformance of an observable trace to a declared contract; it does
not establish that the contract is appropriate, that an action was harmless,
or that the model's internal reasoning is faithfully captured. Logs can be
incomplete or tampered with unless protected by an external append-only
mechanism, so provenance and retention must be reported separately. Scores are
not normative NIST guidance and should not be aggregated with citation-quality
scores without a pre-registered weighting rule.
