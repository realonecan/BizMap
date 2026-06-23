# ADR-0003: Data Ownership and Codex Collaboration

Date: 2026-06-23
Status: Accepted

## Context

BizMap depends on multiple heterogeneous data sources: Yandex-like businesses/reviews/activity, OpenStreetMap-like roads/buildings/POIs, official/local district and mahalla data, and custom enriched taxonomies. The work needs multiple Codex agents over time, but unbounded agents can overwrite each other, invent incompatible schemas, leak local paths, or mix parsing, normalization, scoring, and reporting.

## Decision

Use lightweight source-owner role documents plus shared data contracts.

Shared data contracts live in `docs/ai/data/`:

- `source-registry.md`
- `pipeline-map.md`
- `local-data-inventory.template.md`

Owner role contracts live in `docs/ai/owners/`:

- `yandex-data-owner.md`
- `osm-data-owner.md`
- `official-geo-social-owner.md`
- `geospatial-normalization-owner.md`
- `data-qa-owner.md`

Owner docs are role contracts, not automatically loaded system instructions. Each new Codex thread must explicitly assign the role and list the docs to read.

The parent agent owns shared memory updates, ADRs, cross-owner conflicts, and final integration decisions.

## Operating Rules

- Keep owner docs short and practical.
- One owner per bounded data responsibility.
- No two agents edit the same file unless explicitly assigned.
- Source owners produce source inventories, parser/preprocessing contracts, QA findings, risks, and handoff notes.
- Source owners do not write scorecard formulas, report prompts, or shared ADRs unless explicitly assigned.
- Real local paths and sensitive source locations must not be added to shared docs without explicit approval.
- Use a tracked template for local inventory and decide separately whether to create an untracked local inventory file.

## Considered Options

### Random owner markdown files only

Rejected. Arbitrary docs are easy to ignore unless each thread is explicitly told to read them.

### Custom `.codex/agents/*.toml` immediately

Rejected for now. Custom agents are useful after roles stabilize, but they add setup overhead before we know the repeated workflows.

### One giant data plan

Rejected. It would become stale and encourage broad agents to edit shared files.

### Lightweight owner docs plus shared contracts

Accepted. This gives clear boundaries now and can later evolve into custom agents or skills if repeated workflows justify it.

## Consequences

Positive:

- Data work can be split across Codex threads without losing ownership boundaries.
- Source-specific parsing stays separate from normalization, scoring, and reporting.
- Future agents have a clear startup prompt and handoff format.
- Local data paths are handled cautiously.

Negative:

- Every owner thread must be started with the correct prompt and docs.
- Parent agent must actively resolve cross-owner disagreements.
- The docs must stay lightweight or they become process debt.

## Review

Revisit after the first two source-owner passes, likely official geo/social and Yandex data.
