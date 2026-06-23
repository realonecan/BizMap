# Open Questions

Last updated: 2026-06-23

Use this file for unresolved issues that affect product direction, architecture, domain logic, implementation, or risk.

| ID | Question | Owner | Status | Next Step |
| --- | --- | --- | --- | --- |
| Q-0001 | What exact problem does BizMap solve? | Project owner | Resolved | See `project-brief.md` and `decisions/ADR-0001-v1-scope-and-analysis-boundary.md`. |
| Q-0002 | Who are the primary users? | Project owner | Resolved | V1 targets SMB entrepreneurs and business teams; see `project-brief.md`. |
| Q-0003 | What are the core domain entities and rules? | Project owner / parent agent | Partially resolved | Initial domain model exists; refine after first scorecard design. |
| Q-0004 | What technical stack should be used? | Parent agent | Open | Decide after goals and constraints are clear. |
| Q-0005 | What exact source licenses/permissions apply to map, review, attendance, and POI data? | Parent agent / legal reviewer | Open | Research source terms before production ingestion or storage. |
| Q-0006 | What H3/grid resolution and catchment radius should define micro-zones for quick-service? | Parent agent | Partially resolved | 500m catchment accepted for Yunusobod pilot; exact H3 resolution remains open. |
| Q-0007 | What is the exact quick-service scorecard formula and internal weight configuration? | Parent agent | Partially resolved | Components, starting weights, and cluster/saturation rule accepted; exact formulas and thresholds remain open. |
| Q-0008 | What minimum evidence floor makes a micro-zone eligible for top ranking? | Parent agent | Open | Define blocker vs low-confidence thresholds. |
| Q-0009 | What exact structured JSON schema should the LLM report return? | Parent agent | Open | Draft and test schema before UI work. |
| Q-0010 | Which Tashkent district should be used for the first offline pilot report? | Project owner | Resolved | Yunusobod district accepted. |
| Q-0011 | How should raw categories map into the four eatery profiles and secondary tags? | Parent agent | Open | Build taxonomy mapping and review edge cases. |
| Q-0012 | What user-facing Russian wording should be used for confidence, caveats, and sparse signals? | Project owner / UX reviewer | Open | Draft report language and avoid wording that blames data collection. |
| Q-0013 | What validation method proves that the top zones are directionally useful? | Project owner / parent agent | Open | Define local expert review or manual scouting checklist. |
| Q-0014 | What outcome labels could later support calibrated or learned weights? | Parent agent | Open | Identify future data: openings, closures, sales, visits, loan repayment, or expert labels. |
| Q-0015 | What geographic deduplication distance should separate final top-5 Yunusobod zones? | Parent agent | Open | Start with 600-800m candidate spacing and adjust after inspecting outputs. |
| Q-0016 | How should direct saturation thresholds differ between chains, independents, and mixed food clusters? | Parent agent | Open | Define after sample data distributions are inspected. |
| Q-0017 | What source-owner structure should guide data collaboration? | Parent agent | Resolved | See `decisions/ADR-0003-data-ownership-and-codex-collaboration.md` and `owners/INDEX.md`. |
| Q-0018 | How should real local data paths be recorded without leaking personal/sensitive paths into shared docs? | Project owner / parent agent | Open | Decide whether to create a local untracked inventory file and possibly a `.gitignore` rule. |
| Q-0019 | Which exact local files should the official geo/social owner inspect first? | Project owner | Open | Provide or record approved paths for Yunusobod/district/mahalla GeoJSON and social stats. |
| Q-0020 | What preprocessing outputs must each source owner produce before normalization? | Parent agent / source owners | Open | Fill `data/source-registry.md` and owner docs after inspecting actual data. |

## Resolution Rules

- Do not delete resolved questions immediately.
- Mark them resolved and link to the ADR, research note, or section that resolved them.
- If a question blocks implementation, say so explicitly in `current-state.md`.
