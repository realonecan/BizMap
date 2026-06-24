# Risks

Last updated: 2026-06-24

Use this file to track edge cases, code smells, anti-patterns, security concerns, and architecture risks.

| ID | Risk | Impact | Likelihood | Status | Mitigation |
| --- | --- | --- | --- | --- | --- |
| R-0001 | Starting implementation before goals and domain rules are defined. | High | Medium | Reduced | Initial brief/domain/ADR now exist; still avoid app build before scorecard and schema are defined. |
| R-0002 | Allowing project context to live only in chat history. | High | Medium | Reduced | Keep durable context in `docs/ai/` and update `current-state.md`. |
| R-0003 | Multiple agents editing the same file without explicit coordination. | Medium | Medium | Open | Assign bounded ownership before edits. |
| R-0004 | Architecture chosen before constraints and workflows are known. | High | Medium | Reduced | V1 scope is accepted; technical stack remains open until scorecard/report needs are clearer. |
| R-0005 | LLM becomes the hidden scoring engine. | High | Medium | Open | Deterministic scorecard ranks zones; LLM only explains evidence packets. |
| R-0006 | False precision from exact public suitability scores. | High | High | Open | Hide exact numeric scores from normal users; show rank, labels, reasons, and confidence. |
| R-0007 | Sparse data is mistaken for low competition and treated as opportunity. | High | High | Open | Missing non-critical data lowers confidence; top ranking requires an evidence floor. |
| R-0008 | Scraped/API data violates source terms or storage restrictions. | High | Medium | Open | Resolve licensing before production ingestion; Yandex/API-derived data needs special review. |
| R-0009 | Demand proxies are presented as real demand. | High | Medium | Open | Label demand signals as proxies unless validated demand data exists. |
| R-0010 | Raw source tables become the product/domain model. | Medium | High | Open | Build normalized analytical entities: micro-zone, scorecard, evidence packet, report. |
| R-0011 | Whole-district analysis hides street-level differences. | High | Medium | Reduced | Use district only as boundary; recommend micro-zones inside it. |
| R-0012 | Competitor density is interpreted incorrectly. | High | Medium | Open | Separate direct competitors, indirect competitors, chains, and anchors. |
| R-0013 | Chains are treated as normal competitors only. | Medium | Medium | Open | Model chain presence as both demand validation and competitive pressure. |
| R-0014 | Review pain analysis names or shames individual competitors. | Medium | Medium | Open | Aggregate pain themes at zone level by default. |
| R-0015 | Review data is biased, duplicated, stale, or source-skewed. | Medium | High | Open | Track review volume, recency, source, and confidence. |
| R-0016 | Premature ML/learned weights without outcome labels. | High | Medium | Open | Keep weights internal/configured until reliable outcomes exist. |
| R-0017 | User-configurable weights create bad decisions and UI complexity. | Medium | Medium | Mitigated | Users cannot configure weights in v1. |
| R-0018 | Overbroad roadmap dilutes the first proof. | High | High | Open | Prove quick-service in Tashkent first, then expand profiles, then build app, then new verticals. |
| R-0019 | Report prose becomes generic and could apply to any district. | High | Medium | Open | Require structured evidence, comparative zone analysis, and specific offline checks. |
| R-0020 | Source freshness and geometry quality are not tracked. | Medium | Medium | Open | Include data freshness and geometry quality in confidence. |
| R-0021 | Top 5 zones collapse into the same overlapping cluster. | Medium | High | Open | Score all cells, then geographically deduplicate final recommendations. |
| R-0022 | Food clusters are always rewarded even when they are saturated. | High | Medium | Open | Use separate food demand proof, direct saturation, chain pressure, and differentiation signals. |
| R-0023 | Weak competitors are treated as opportunity without enough demand. | High | Medium | Open | Require credible demand/access signals before counting competitor pain as opportunity. |
| R-0024 | Mahalla polygons become the scoring unit and hide street-scale differences. | Medium | Medium | Mitigated | Use mahallas for context/reporting; use H3/grid micro-zones for ranking. |
| R-0025 | Owner docs become heavy process instead of useful boundaries. | Medium | Medium | Open | Keep owner docs short: mission, owned data, non-ownership, inputs, outputs, QA, risks, handoff. |
| R-0026 | Future Codex threads assume owner docs are auto-loaded instructions. | Medium | High | Open | Explicitly prompt each thread with the owner role and files to read. |
| R-0027 | Local data paths or sensitive scraped-data locations are committed accidentally. | High | Medium | Open | Use a template for shared docs; raw-handoff wrapper sanitizes Yandex paths and README warns not to commit generated raw artifacts; still decide local untracked inventory handling before recording real paths. |
| R-0028 | Multiple source owners invent incompatible category names or schemas. | High | Medium | Open | Keep shared source registry and normalization contracts; parent resolves cross-owner taxonomy decisions. |
| R-0029 | Source owners write directly into scorecard/report logic. | High | Medium | Open | Source owners produce raw/preprocessed contracts only; normalization and scoring remain separate ownership areas. |
| R-0030 | Yandex-derived district boundary files are used without resolving source/license constraints. | High | Medium | Open | Treat Yandex displayGeometry boundaries as pilot-only until source-use rights are clarified. |
| R-0031 | Mahalla names differ across geometry/stat sources and cause bad joins. | Medium | Medium | Reduced for Yunusobod | Use `stir` as primary join key; owner pass found 64/64 STIR matches and 64/64 name mismatches. |
| R-0032 | AI-generated CERR insight text is mistaken for official social metrics. | Medium | Medium | Open | Store `ai_insights` separately or mark as derived/untrusted; exclude from deterministic scoring unless explicitly approved later. |
| R-0033 | CERR mahalla union and district boundary differences distort H3 candidates near edges. | Medium | Medium | Open | Geospatial normalization owner must choose and document authoritative boundary strategy. |
| R-0034 | Euclidean 500m catchments overstate accessibility where roads, crossings, or barriers matter. | Medium | Medium | Open | Use projected/geodesic 500m only for pilot; revisit pedestrian-network catchments after road/pedestrian data is available. |
| R-0035 | H3 resolution 9 is too sparse or too noisy once real businesses/POIs are loaded. | Medium | Medium | Open | Validate resolution after point-density source passes; revisit before broad rollout. |
| R-0036 | One-off parsers bake Yunusobod/CERR assumptions directly into scoring. | High | Medium | Reduced | Shared local processing format/runtime is now ADR-0004: Parquet/GeoParquet artifacts plus JSON manifests and DuckDB/Python runtime. Source wrappers must target this pattern before scoring. |
| R-0037 | Null social-stat fields are accidentally treated as zeros. | Medium | Medium | Reduced for official geo/social | Official geo/social contract requires preserving null as unknown/not provided; confidence, not suitability, should absorb missing optional data. |
| R-0038 | Parent agent marks a source contract accepted before owner-agent critique. | Medium | Medium | Reduced | Owner-agent critique was run after the process issue; current-state now records the disagreement and the contract was tightened before moving to the next source family. |
| R-0039 | Yandex source draft is mistaken for a parser-ready contract. | High | Medium | Open | Treat `yandex-source-inventory-and-preprocessing-contract.md` as draft from observed facts; require fresh current-export schema, coverage, and freshness validation before parser implementation. |
| R-0040 | Delegated agent commits despite a parent instruction not to commit. | Medium | Low | Open | Parent must review committed owner output, record process issue when material, and keep future delegated prompts explicit about commit authority. |
| R-0041 | The completed Yunusobod restaurants export is reused as final Phase 0 evidence even though it lacks newer coverage/activity/freshness fields. | High | Medium | Open | Use it only as a sample artifact; require a current/fresh export validation report before scoring or report generation. |
| R-0042 | Scraper/export metadata with absolute local paths leaks into committed docs or downstream raw handoff. | High | Medium | Reduced for Yandex handoff | Yandex raw-handoff wrapper recursively sanitizes path-like strings, Data QA found 0 absolute local path hits in inspected wrapped outputs, and tests cover path hygiene; keep real local paths out of shared docs unless explicitly approved. |
| R-0043 | Existing validation scripts validate an older MVP shape instead of Yunusobod restaurants outputs. | Medium | Medium | Reduced | Added `tools/validation/validate_yandex_export.py`; next risk is ensuring the validator is rerun on a fresh/current 42-query export before raw handoff. |
| R-0044 | A `not_ready` validation report is ignored and old Yandex export data is used for scoring. | High | Medium | Open | Treat `data/yandex-current-export-validation-report.md` as a blocker: existing completed export is sample-only until a fresh/current export passes validation. |
| R-0045 | Fresh Yandex export attempts are blocked by live-source throttling before producing validation files. | High | Medium | Reduced | Controlled capped run produced fresh 42-query files and validator result; future fuller runs still need source-run controls and should stop on repeated soft-blocks. |
| R-0046 | The fresh capped Yandex export is mistaken for exhaustive district coverage. | High | Medium | Open for scoring, reduced for limited prototype | Data QA accepts the wrapped output only for raw handoff and limited business point-density prototype after polygon filtering. Final scoring and exhaustive competitor claims remain blocked without fuller coverage or an explicit parent/Data QA waiver. |
| R-0047 | Capped review fields are interpreted as real review coverage. | High | Medium | Reduced for current handoff, open for review scoring | Preserve collection caps and distinguish capped review evidence from true source coverage. Data QA blocks review pain, sentiment, freshness, and zone-confidence use for the current 60-review handoff. |
| R-0048 | Raw-handoff hashes or review-date helpers are implemented inconsistently across source wrappers. | Medium | Medium | Reduced for Yandex handoff | ADR-0004 defines SHA-256 over deterministic canonical JSON for raw row hashes and conservative raw review date helpers; Yandex wrapper tests cover this, but later source wrappers must reuse the pattern. |
| R-0049 | GeoParquet files are written without valid geometry/CRS metadata. | Medium | Medium | Open | Wrapper and geospatial implementation tests must verify GeoParquet metadata before normalized geometry layers consume artifacts. |
| R-0050 | Bbox export leakage is counted as district competitor density. | High | High | Reduced for current Yandex handoff, open for future sources | Geospatial owner found 376/604 wrapped Yandex business points outside the accepted Yunusobod boundary. Downstream H3/business-density prototype may use only the 228 inside-boundary points and must keep capped-density labels. |
| R-0051 | H3 center-inside candidate generation drops inside-boundary edge signals. | Medium | High | Mitigated for Yunusobod candidate layer | Owner decision replaced center-inside-only inclusion with `boundary_overlap_positive_area`; current implementation assigns 228/228 inside-boundary capped business points. Keep the policy visible for future districts. |
| R-0052 | Low clipped-area H3 edge candidates distort density-per-km2 metrics. | Medium | High | Open | Current boundary-overlap layer has 119 low clipped-area edge candidates and minimum clipped-area ratio about 0.00048. Feature/scoring work must handle these through confidence, eligibility, clipping-aware features, or explicit exclusion rules before ranking. |
| R-0053 | The OSM/POI/access contract is mistaken for inspected source availability. | High | Medium | Reduced for first dry run, open overall | The contract is planning-only: no local OSM/POI/access artifacts were named or inspected. First normalized feature-layer dry run keeps these signals disabled unless source discovery and QA complete first; implementation still needs source discovery, freshness, coverage, CRS, and geometry QA. |
| R-0054 | OSM-like food POIs double-count Yandex businesses and inflate competition or demand. | High | Medium | Open | Do not merge or count OSM-like food POIs with Yandex businesses until parent/taxonomy/Data QA define a duplicate and collision policy. |
| R-0055 | OSM road, pedestrian, building, or parking tags are overinterpreted as real access, walkability, commercial frontage, or parking availability. | High | High | Open | Treat these as sparse-source proxies until validated; missing tags mean unknown, not absence or zero. Keep proxy labels and confidence penalties visible in feature-layer dry runs. |
| R-0056 | OSM/access extracts that cover only Yunusobod undercount 500m edge catchments. | Medium | Medium | Open | Require source coverage metadata around the district boundary, store source-coverage ratios, and penalize edge catchments instead of zero-filling missing outside-district signals. |

## Risk Review Rules

- Add new risks as soon as they are discovered.
- Link risks to ADRs or research notes when decisions mitigate or accept them.
- Do not hide unresolved architectural disagreement; summarize it in `current-state.md`.
