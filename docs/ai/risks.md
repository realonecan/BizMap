# Risks

Last updated: 2026-06-23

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
| R-0027 | Local data paths or sensitive scraped-data locations are committed accidentally. | High | Medium | Open | Use a template for shared docs; decide local untracked inventory handling before recording real paths. |
| R-0028 | Multiple source owners invent incompatible category names or schemas. | High | Medium | Open | Keep shared source registry and normalization contracts; parent resolves cross-owner taxonomy decisions. |
| R-0029 | Source owners write directly into scorecard/report logic. | High | Medium | Open | Source owners produce raw/preprocessed contracts only; normalization and scoring remain separate ownership areas. |

## Risk Review Rules

- Add new risks as soon as they are discovered.
- Link risks to ADRs or research notes when decisions mitigate or accept them.
- Do not hide unresolved architectural disagreement; summarize it in `current-state.md`.
