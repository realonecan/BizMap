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
Suggest a next step only if it is directly useful for handoff; otherwise leave next-step planning to the parent.
```

## Parent-Agent Restrictions

The parent agent coordinates owner work but does not write owner-owned outputs.

Parent-owned files:

- `docs/ai/current-state.md`
- `docs/ai/INDEX.md`
- `docs/ai/open-questions.md`
- `docs/ai/risks.md`
- `docs/ai/decisions/ADR-*.md`
- process docs such as `AGENTS.md` and owner-role indexes

Owner-owned outputs:

- source inventories,
- source preprocessing contracts,
- parser contracts,
- source QA notes,
- owner plans,
- bounded research notes.

Rules:

- If the next step is source-specific, assign it to that source owner first.
- Parent may not create an owner-owned draft and then ask a critique agent to approve it afterward.
- Parent may update shared memory only after the owner report exists, or when the user explicitly assigns the parent a process/shared-memory edit.
- If parent accidentally performs owner-owned work, it must stop, disclose the process error, and wait for user direction or owner acceptance before moving phases.
- Parent should propose the next logical project step after accepted work, but must route source-specific work to the correct owner instead of starting it directly.

## Handoff Rules

- Owner output should be a concise note or patch, not raw chat sprawl.
- Owner must list input files/paths inspected.
- Owner must separate facts, assumptions, and recommendations.
- Owner must record source/license uncertainty.
- Owner may suggest the next handoff step when it follows directly from the completed task; otherwise the parent decides next-step sequencing.
- Parent agent resolves cross-owner disagreements and updates shared memory.

## Parallel Owner Work

- Parent may run several owner/research agents in parallel when their scopes and write files are disjoint.
- Parallel owner agents must not assume they are alone in the repository.
- Each parallel agent must state its owned output file and avoid shared-memory files unless explicitly assigned.
- Parser validation, source QA, and external research are good parallel candidates when their outputs are separate.
- Delegated owner/research agents must not commit, spawn other agents, create threads, or widen their own scope unless the parent assignment explicitly allows it.
