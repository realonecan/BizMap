# Open Questions

Last updated: 2026-06-24

Use this file for unresolved issues that affect product direction, architecture, domain logic, implementation, or risk.

| ID | Question | Owner | Status | Next Step |
| --- | --- | --- | --- | --- |
| Q-0001 | What exact problem does BizMap solve? | Project owner | Resolved | See `project-brief.md` and `decisions/ADR-0001-v1-scope-and-analysis-boundary.md`. |
| Q-0002 | Who are the primary users? | Project owner | Resolved | V1 targets SMB entrepreneurs and business teams; see `project-brief.md`. |
| Q-0003 | What are the core domain entities and rules? | Project owner / parent agent | Partially resolved | Initial domain model exists; refine after first scorecard design. |
| Q-0004 | What application/product technical stack should be used? | Parent agent | Open | Decide after offline pilot needs are clearer. Phase 0 local data processing runtime is resolved in ADR-0004. |
| Q-0005 | What exact source licenses/permissions apply to map, review, attendance, and POI data? | Parent agent / legal reviewer | Open | Research source terms before production ingestion or storage. |
| Q-0006 | What H3/grid resolution and catchment radius should define micro-zones for quick-service? | Parent agent | Partially resolved | 500m catchment and H3 resolution 9 recommended for pilot v0; next validate candidate density using the 228 inside-boundary capped Yandex points plus later POI/access data. |
| Q-0007 | What is the exact quick-service scorecard formula and internal weight configuration? | Parent agent | Partially resolved | Components, starting weights, and cluster/saturation rule accepted; exact formulas and thresholds remain open. |
| Q-0008 | What minimum evidence floor makes a micro-zone eligible for top ranking? | Parent agent | Open | Define blocker vs low-confidence thresholds. |
| Q-0009 | What exact structured JSON schema should the LLM report return? | Parent agent | Open | Draft and test schema before UI work. |
| Q-0010 | Which Tashkent district should be used for the first offline pilot report? | Project owner | Resolved | Yunusobod district accepted. |
| Q-0011 | How should raw categories map into the four eatery profiles and secondary tags? | Parent agent | Open | Build taxonomy mapping and review edge cases. |
| Q-0012 | What user-facing Russian wording should be used for confidence, caveats, and sparse signals? | Project owner / UX reviewer | Open | Draft report language and avoid wording that blames data collection. |
| Q-0013 | What validation method proves that the top zones are directionally useful? | Project owner / parent agent | Open | Define local expert review or manual scouting checklist. |
| Q-0014 | What outcome labels could later support calibrated or learned weights? | Parent agent | Open | Identify future data: openings, closures, sales, visits, loan repayment, or expert labels. |
| Q-0015 | What geographic deduplication distance should separate final top-5 Yunusobod zones? | Parent agent | Partially resolved | Geospatial owner recommends 800m minimum projected distance for pilot v0; validate after scoring outputs exist. |
| Q-0016 | How should direct saturation thresholds differ between chains, independents, and mixed food clusters? | Parent agent | Open | Define after sample data distributions are inspected. |
| Q-0017 | What source-owner structure should guide data collaboration? | Parent agent | Resolved | See `decisions/ADR-0003-data-ownership-and-codex-collaboration.md` and `owners/INDEX.md`. |
| Q-0018 | How should real local data paths be recorded without leaking personal/sensitive paths into shared docs? | Project owner / parent agent | Open | Decide whether to create a local untracked inventory file and possibly a `.gitignore` rule. |
| Q-0019 | Which exact local files should the official geo/social owner inspect first? | Project owner | Partially resolved | Official geo/social owner inspected Yunusobod/Tashkent source signatures; real local roots are not committed. See `data/official-geo-social-inventory.md`. |
| Q-0020 | What preprocessing outputs must each source owner produce before normalization? | Parent agent / source owners | Partially resolved | Official geo/social contract is tightened; Yandex source owner draft plus raw-handoff/provenance contract exist for `raw_businesses`, `raw_reviews`, and conditional `raw_yandex_attendance`; OSM/custom source contracts remain open. |
| Q-0025 | What shared local processing format/runtime should source parsers target? | Parent agent / implementation owner | Resolved | Use Parquet for non-spatial artifacts, GeoParquet for geometry-bearing artifacts, JSON manifests for provenance, and Python + DuckDB as local runtime. See `decisions/ADR-0004-shared-local-processing-format-and-runtime.md`. |
| Q-0026 | Does the current Yandex scraper/export schema match the owner draft contract? | Yandex data owner / implementation owner | Partially resolved | Fresh capped export schema check, raw-handoff/provenance contract, wrapper implementation, and wrapped handoff Gate A acceptance are complete. Remaining work is optional attendance/activity and any future fuller-coverage export contract. |
| Q-0029 | How should the Yandex scraper be run without triggering live-source throttling while preserving 42-query coverage? | Yandex data owner / data QA owner | Partially resolved | Controlled capped run completed 42/42 without a soft-block exit and wrapped handoff Gate A passed. Capped coverage is accepted only for raw handoff and limited point-density prototype after polygon filtering; fuller scoring coverage remains unresolved. |
| Q-0027 | Is Yandex attendance/activity stable and useful enough for Phase 0 scoring? | Yandex data owner / parent scoring owner | Open | Static inspection found code/staged support but no stable completed-export coverage; validate payload shape, coverage, comparability, and freshness before using it beyond confidence/demand hints. |
| Q-0028 | What exact validation thresholds make Yandex business/review outputs acceptable for Phase 0 scoring? | Yandex data owner / data QA owner | Partially resolved | Initial validator thresholds exist in `tools/validation/validate_yandex_export.py`; refine thresholds after a fresh/current export profile. |
| Q-0021 | What is the source/license status of the CERR archive and Yandex-derived district boundary GeoJSON files? | Parent agent / legal reviewer | Open | Resolve before production ingestion/storage. |
| Q-0022 | Which Yunusobod boundary should be authoritative for H3/grid generation? | Parent agent / geospatial normalization owner | Partially resolved | Geospatial owner used the accepted Yandex-derived boundary for polygon-filter QA; CERR union differed by 0.742011% of accepted boundary area and caused 0 point-inclusion disagreements for current business points. Production/source-use decision remains open. |
| Q-0023 | Is H3 resolution 9 and 800m top-zone deduplication appropriate after real business/POI density is loaded? | Geospatial normalization owner / parent agent | Partially resolved | H3 res 9 boundary-overlap candidate layer generated 389 candidates and assigned 228/228 inside-boundary capped business points. Keep resolution and 800m dedupe under review after POI/access data exists and before scoring/top-5 deduplication. |
| Q-0024 | Should v1 eventually use pedestrian-network catchments instead of Euclidean 500m buffers? | Parent agent | Open | Keep Euclidean/projected 500m for pilot; revisit after roads/pedestrian infrastructure source pass. |
| Q-0030 | Is the fresh capped Yandex export sufficient for prototype feature/scoring work, or only for schema/raw-handoff validation? | Parent agent / Yandex data owner / data QA owner | Partially resolved | Data QA and geospatial owner accept it for raw handoff and limited H3/business-density prototype using only 228 inside-boundary points. It is not accepted for final scoring, review pain/freshness scoring, attendance/activity features, production claims, or exhaustive competitor saturation claims. |
| Q-0031 | How should inside-boundary business points be handled when their H3 cell center is outside the accepted district boundary? | Geospatial normalization owner / parent agent | Resolved | Use `boundary_overlap_positive_area` candidate inclusion; do not nearest-assign and do not make candidates business-driven. Current implementation assigns 228/228 inside-boundary capped business points. See `data/h3-edge-assignment-policy.md` and `data/yunusobod-h3-candidate-layer-qa.md`. |

## Resolution Rules

- Do not delete resolved questions immediately.
- Mark them resolved and link to the ADR, research note, or section that resolved them.
- If a question blocks implementation, say so explicitly in `current-state.md`.
