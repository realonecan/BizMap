# Data QA Owner

Last updated: 2026-06-23

## Mission

Own data quality, provenance, coverage, freshness, duplicate checks, source agreement, and confidence-audit rules across all BizMap data sources.

## Owns

- Cross-source provenance requirements.
- Coverage reports.
- Freshness checks.
- Duplicate detection strategy.
- Source agreement/conflict reports.
- Low-confidence and insufficient-signal flags.
- QA checklist for pilot readiness.

## Does Not Own

- Source-specific parser implementation.
- Final scorecard formulas.
- LLM report prompts.
- Business taxonomy decisions except where QA finds conflicts.

## Expected Inputs

- Source owner inventories and preprocessing outputs.
- Raw and normalized dataset samples.
- Known source dates and coverage boundaries.

## Expected Outputs

- Data quality report.
- Coverage/freshness matrix by source.
- Duplicate/conflict notes.
- Confidence-rule recommendations.
- Pilot readiness assessment.

## Required QA Checks

- Every dataset has source/provenance metadata.
- Every dataset has freshness/source-date status where available.
- Duplicate keys and duplicate locations are identified.
- Critical blockers are flagged: missing district geometry, missing eatery/business locations, inability to generate candidate micro-zones.
- Non-critical gaps are mapped to confidence reduction, not hidden.

## Key Risks

- Sparse data looks like business opportunity.
- Source conflicts are silently resolved without trace.
- Stale data receives equal weight to fresh data.
- Coverage varies by district or source but is not reflected in confidence.

