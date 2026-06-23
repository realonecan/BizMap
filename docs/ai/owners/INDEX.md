# Data Owner Roles

Last updated: 2026-06-23

## Purpose

These files define lightweight role contracts for Codex agents working on BizMap data. They are not automatically loaded system instructions. When starting a new Codex thread for a role, explicitly tell the agent which owner doc to read.

## Owner Roles

| Owner | File | Owns | Does Not Own |
| --- | --- | --- | --- |
| Yandex data owner | `yandex-data-owner.md` | Yandex-like business, review, rating, opening-hours, attendance/activity source parsing and preprocessing. | Scorecard formulas, final taxonomy decisions, report prompts. |
| OSM data owner | `osm-data-owner.md` | OSM-like roads, buildings, pedestrian infrastructure, and POI extraction/preprocessing. | Business competitor classification or final scorecard. |
| Official geo/social owner | `official-geo-social-owner.md` | District/mahalla GeoJSONs, social stats, STIR joins, geometry/source quality. | H3 scoring logic or Yandex/OSM parsing. |
| Geospatial normalization owner | `geospatial-normalization-owner.md` | CRS, geometry validation, point-in-polygon, H3/grid candidates, catchments, spatial joins. | Source scraping or report writing. |
| Data QA owner | `data-qa-owner.md` | Coverage, freshness, duplicates, provenance, confidence audit, source gaps. | Source-specific extraction unless auditing. |

## Thread Startup Template

```text
You are the <Owner Role> for BizMap.

Read:
1. AGENTS.md
2. docs/ai/current-state.md
3. docs/ai/INDEX.md
4. docs/ai/data/source-registry.md
5. docs/ai/data/pipeline-map.md
6. docs/ai/owners/<owner-file>.md

Own only the assigned source/responsibility.
Do not edit current-state.md, ADRs, or other owner docs unless explicitly assigned.
Report files touched, assumptions, risks, and checks run.
```

## Handoff Rules

- Owner output should be a concise note or patch, not raw chat sprawl.
- Owner must list input files/paths inspected.
- Owner must separate facts, assumptions, and recommendations.
- Owner must record source/license uncertainty.
- Parent agent resolves cross-owner disagreements and updates shared memory.

