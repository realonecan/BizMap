# План report-stage renderer / prompt для Yunusobod

Status/verdict: `draft_plan_for_parent_review`

Роль владельца: bounded report-owner

## Классификация

Это owner-owned плановый документ для следующего report-stage слоя после принятого internal structured-review artifact.

Файл не является реализацией, production prompt, LLM/API вызовом, prose report, публичным renderer output или пользовательским текстом. Он не разрешает генерацию отчета. Он задает fail-closed план, который следующий implementation-owner сможет реализовать только после parent review и отдельной критики.

## Текущая стартовая точка

Текущий принятый стек входов:

- internal evidence packets приняты с ограничениями;
- internal structured-review artifact принят с ограничениями;
- manifest и validation structured-review подтверждают internal-only статус.

Текущие жесткие блоки остаются в силе:

- LLM calls;
- report prose;
- public rendering;
- public top-5 recommendations;
- exact public scores;
- recommendation levels;
- production/source-use-safe claims;
- user-facing claims;
- любые confidence upgrades выше packet ceilings.

Report-stage не должен ослаблять upstream flags: `report_generation_allowed=false`, `public_claims_allowed=false`, `exact_public_scores_allowed=false`. Если будущему этапу нужны новые разрешения, они должны появиться через явное parent/Data-QA accepted transition, а не через renderer code, prompt wording или model output.

## Вход report-stage

Runtime input для следующего deterministic report-stage preflight должен быть ограничен:

- принятым `yunusobod_structured_review.json`;
- его `manifest.json`;
- его `validation.json`;
- при необходимости исходным accepted evidence-packet artifact плюс manifest/validation только для trace equality checks.

Опциональное чтение evidence packets является audit-only. Оно не должно передавать в LLM или renderer `internal_diagnostics`, exact internal scores, raw score components или raw source facts.

Display metadata для публичного rendering сейчас отсутствует. Чтобы не нарушить evidence-packet-only boundary, display metadata должна быть добавлена upstream как Data-QA accepted evidence-packet или structured-review extension до использования renderer. Report-stage runtime не должен читать chat history, local knowledge, project docs или hard-coded constants как источник display metadata.

## Разрешенные и запрещенные артефакты

Разрешено для чтения implementation-owner как проектный контекст:

- `docs/ai/current-state.md`;
- `docs/ai/INDEX.md`;
- `docs/ai/open-questions.md`;
- `docs/ai/risks.md`;
- `docs/ai/domain-model.md`;
- `docs/ai/phase-0-pilot-plan.md`;
- `docs/ai/reporting/yunusobod-structured-report-contract.md`;
- `docs/ai/reporting/yunusobod-structured-report-contract-final-review.md`;
- `docs/ai/reporting/yunusobod-structured-review-data-qa-report.md`;
- `docs/ai/data/yunusobod-scorecard-evidence-packets-data-qa-report.md`.

Разрешено для future report-stage runtime:

- accepted structured-review JSON, manifest и validation;
- accepted evidence-packet JSON, manifest и validation только для trace/audit checks;
- future accepted packet-embedded display metadata, если она создана и QA-accepted.

Запрещено для report-stage runtime и LLM:

- raw Yandex, OSM, official geo/social, feature-layer, gate, formula, ranking или dedup artifacts как fact sources;
- source wrappers, tests, code comments, README или project docs как evidence;
- chat history, local machine knowledge, web search, browser state или вручную введенные labels;
- unapproved constants files;
- реальные локальные пути или web URLs;
- любой artifact с failed validation или unresolved blockers.

## Разделение boundaries

### 1. Internal structured review

Уже реализован и QA-accepted with restrictions. Он code-only/internal и может организовывать packet evidence, но не создает report text, public display fields, recommendation labels или user-facing claims.

### 2. Report-stage preflight

Детерминированный слой без LLM. Он валидирует structured-review artifact, сверяет optional evidence-packet audit source, проверяет guardrails и выдает blocked или ready status. На текущих inputs безопасный ожидаемый результат: blocked для report/prose/public rendering, потому что upstream report-generation и public-claim flags остаются false.

### 3. LLM prompt boundary

LLM call не разрешен, пока будущая preflight implementation и ее QA pass явно не разрешат internal draft. Когда это будет разрешено, LLM должен получить только locked prompt envelope, построенный из accepted report-stage input. Prompt envelope не должен включать raw artifacts, exact scores, internal diagnostics, formula weights, hidden rankings или unapproved display labels.

### 4. Renderer boundary

Renderer должен быть детерминированным. Он может render только validated structured fields или approved phrase IDs. Он не должен rank zones, create claims, infer labels, upgrade confidence, repair missing metadata или invent text для blocked components. Если LLM output отсутствует или invalid, renderer не должен создавать partial public report.

### 5. Public/display output

Public/display output остается blocked до отдельной report-stage QA acceptance generated artifacts. Public top-5 framing, display labels, recommendation levels, exact public scores и user-facing claims должны оставаться false до этого QA pass.

### 6. QA boundary

Report-stage QA должна проверить preflight output, prompt envelope, любой LLM draft, renderer output, manifest, validation, path hygiene, encoding и claim safety до принятия любого report content как pilot output.

## LLM guardrails

LLM не должен становиться scoring engine:

- zone order locked из `dedup_rank_internal`;
- zone IDs и H3 IDs сохраняются exact copy;
- нельзя добавлять, объединять, делить или удалять zones;
- score bands нельзя превращать в recommendation levels;
- exact score, component score, weighted contribution или weight share не должны попадать в prompt или response;
- confidence label не может быть выше upstream confidence ceiling;
- output schema не должна содержать полей, где model выбирает rank, score, label или eligibility.

LLM не должен становиться source of facts:

- каждый allowed claim должен ссылаться на upstream code family, caveat concept или approved display metadata field;
- unknown/missing data остается unknown, blocked или field-verification-required;
- prompt должен запрещать external knowledge и source completion;
- любой model output с untraceable facts, uncited numbers, new place names, source-use assurances или positive claims из blocked components должен отбрасываться целиком.

## Q-0044: access / convenience sub-counts

Решение для следующего плана: не требовать evidence-packet expansion до limited internal report-stage preflight, но оставить positive access/convenience claims blocked.

Текущие packets несут access/convenience как `restricted_proxy` с caveats, но не несут raw road, pedestrian, parking, crossing, visibility или intersection sub-counts. Этого достаточно для caveat propagation и offline validation task IDs. Этого недостаточно для positive report prose о качестве access.

Safe rule:

- текущий report-stage может сохранять только access caveat codes и offline verification tasks;
- positive claims про good access, walkability, parking, visibility, convenient crossings, travel time или easy approach остаются blocked;
- если parent хочет positive access prose, geospatial/Data-QA owner должен сначала расширить evidence packets принятыми sub-counts, coverage caveats, source-use status и validator gates.

## Q-0045: recommendation labels

Решение для следующего плана: оставить recommendation labels blocked.

Нельзя придумывать coarse recommendation label из `score_band_internal`, internal rank, confidence ceiling или selected-zone order. Текущий evidence stack capped/proxy, source-use unresolved и максимум medium confidence. Label mapping будет создавать риск production-ready или validated recommendation strength claims.

Safe rule:

- `recommendation_levels_created=false` остается mandatory;
- public label, badge или phrase ID не должны намекать на strong/medium/weak recommendation;
- rank/order остается internal audit field до public rendering QA;
- будущие labels требуют отдельного UX/Data-QA mapping contract, который учитывает confidence ceilings, blocked claims, source-use status и exact-score leakage.

## Q-0046: display metadata source

Решение для следующего плана: source display metadata upstream, затем propagate ее через accepted packet/structured-review artifacts.

Безопасный источник: небольшой owner-approved scope/display metadata artifact, который читается до report-stage и embedding'ом попадает в evidence-packet или structured-review extension с:

- version;
- owner;
- allowed keys;
- provenance;
- artifact hash;
- language/encoding validation;
- no real local paths;
- no web URLs.

Report-stage runtime и LLM не должны читать этот source напрямую. Они могут читать только propagated, QA-accepted metadata fields. Если propagated display metadata отсутствует, public rendering должен block вместо hard-coded city, district, profile или zone labels.

## Minimal future output shape

Будущая реализация сначала должна создать один deterministic preflight artifact. Она не должна создавать report prose.

Minimal shape:

```json
{
  "schema_version": "bizmap_report_stage_preflight.v0.1",
  "artifact_kind": "report_stage_preflight_internal",
  "status": "blocked_guardrail_error|blocked_until_report_stage_qa|ready_for_internal_prompt_dry_run",
  "input_trace": {
    "structured_review_artifact_kind": "structured_review_internal_dry_run",
    "structured_review_status": "ready_for_internal_review",
    "structured_review_validation_ok": true,
    "evidence_packet_audit_performed": false,
    "packet_order_preserved": true,
    "new_facts_created": false,
    "llm_called": false
  },
  "status_flags": {
    "structured_review_created": true,
    "report_stage_preflight_created": true,
    "prompt_envelope_created": false,
    "llm_report_created": false,
    "report_created": false,
    "report_text_created": false,
    "public_renderer_created": false,
    "public_top5_selection_created": false,
    "user_facing_claims_created": false,
    "exact_public_score_created": false,
    "recommendation_levels_created": false,
    "confidence_upgraded": false
  },
  "locked_zone_refs": [
    {
      "zone_id": "<copied-zone-id>",
      "h3_index": "<copied-h3-index>",
      "dedup_rank_internal": 1,
      "confidence_ceiling": "<copied-confidence-ceiling>"
    }
  ],
  "display_metadata_status": {
    "available": false,
    "source": "not_propagated_in_current_packets",
    "public_render_blocked_if_missing": true
  },
  "prompt_boundary": {
    "llm_call_allowed": false,
    "allowed_input_summary": "structured_codes_only",
    "forbidden_transforms": []
  },
  "renderer_boundary": {
    "renderer_allowed": false,
    "allowed_output_mode": "none_until_report_stage_qa"
  },
  "blocked_claims": {
    "global": [],
    "by_zone": {}
  },
  "validation": {
    "ok": false,
    "blockers": [],
    "warnings": [],
    "gates": {}
  }
}
```

Если artifact в будущей принятой фазе доходит до `ready_for_internal_prompt_dry_run`, он может создать отдельный prompt-envelope artifact. Этот envelope остается internal и сам по себе не выполняет LLM call.

## Validators and tests before any LLM/prose

Required pre-LLM gates:

- input artifact kind, status, manifest и validation gates pass;
- upstream report/public/user-facing flags не overridden silently;
- packet и structured-review zone IDs, H3 IDs, order и counts match;
- code-family propagation остается path-specific и lossless;
- `internal_diagnostics` и exact-score fields отсутствуют из prompt и renderer inputs;
- display metadata либо propagated из accepted upstream artifact, либо marked unavailable with public rendering blocked;
- Q-0044 positive access claims blocked, пока нет accepted packet extension;
- Q-0045 recommendation labels blocked, пока нет separate mapping contract и QA pass;
- source-use-safe, production, revenue, profit, customer-count, success-probability, exhaustive-demand, exhaustive-competition, attendance, review-pain, chain-pressure, direct-saturation и positive access claims blocked;
- confidence ceiling not upgraded;
- нет real local paths или web URLs в outputs;
- Russian text, если later introduced, проходит UTF-8 roundtrip и mojibake checks.

Required test fixture families:

- valid current structured-review input должен produce blocked preflight artifact, not LLM call;
- missing validation или manifest должен block;
- changed zone order должен block;
- added/removed/renamed zone IDs должны block;
- copied exact score field должен block;
- любые `*_ru`, prose, public display, recommendation-level или report-text fields до approval должны block;
- missing display metadata должен block public render, not hard-coded fallback;
- attempted positive access claim без packet sub-count extension должен block;
- attempted recommendation label должен block;
- confidence upgrade должен block;
- path hygiene и encoding failures должны block.

## Failure behavior

Stage должен fail closed.

При insufficient data или guardrail violation:

- emit blocked preflight artifact;
- keep all report/public/user-facing flags false;
- не создавать prompt envelope, если failure не является non-content warning;
- не делать LLM call;
- не render partial text;
- preserve blocker codes и input trace, когда это safe;
- require parent/Data-QA review before rerun.

Missing metadata не является reason to infer labels. Missing access sub-counts не являются reason to claim access quality. Missing review pain evidence не является reason to summarize customer dissatisfaction.

## Claims that must remain blocked

Следующий stage должен сохранять эти claims blocked, пока later owner contract и QA pass явно не изменят статус:

- public top-5 recommendations;
- exact public scores;
- recommendation levels и recommendation-strength labels;
- production readiness;
- source-use-safe/publication-safe claims;
- revenue, profit, customer-count, rent affordability или success probability;
- exhaustive demand или exhaustive competition coverage;
- direct saturation, chain pressure, competitor quality, attendance/activity, review pain, review freshness и sentiment;
- positive access, parking, walkability, crossings, travel time, visibility, frontage или easy approach;
- OSM absence как real-world absence;
- confidence выше upstream ceilings;
- любой claim из chat, local knowledge, web lookup или unapproved constants.

## Следующие owner tasks

1. Parent/report owner: review и critique этого plan до implementation assignment.
2. Data QA owner: определить report-stage QA gates для preflight, prompt envelope, LLM draft, renderer output, path hygiene и encoding.
3. Report/prompt owner: написать prompt-envelope contract, не production prompt, после acceptance этого plan.
4. Evidence-packet или structured-review owner: решить, добавлять ли display metadata propagation для Q-0046.
5. Geospatial/Data-QA owner: решить, нужны ли access/convenience sub-counts для positive access prose, или keep Q-0044 blocked.
6. UX/Data-QA owner: определить или отклонить recommendation-label mapping для Q-0045.
7. Implementation owner: реализовать только deterministic preflight first; LLM и renderer execution остаются later phases.

## Files touched

- `docs/ai/reporting/yunusobod-report-stage-renderer-prompt-plan.md`

## Assumptions

- Accepted internal structured-review artifact остается самым безопасным immediate input после evidence packets.
- Current report-generation и public-claim flags still false and must not be overridden by implementation.
- Report-stage permission requires separate parent/Data-QA accepted transition.
- Display metadata является content-adjacent metadata и должна propagate через accepted artifacts, not hard-coded at render time.

## Risks / unresolved questions

- Q-0044 остается open для positive access claims; этот plan keeps them blocked unless packets are extended and QA-accepted.
- Q-0045 остается open; этот plan keeps recommendation labels blocked.
- Q-0046 остается open until display metadata is propagated through accepted packet or structured-review artifacts.
- Source-use status и OSM/Yandex duplicate policy remain unresolved and continue to block public/source-use-safe claims.
- Если implementation попытается объединить prompt generation, LLM calls, rendering и public display в одном tool, boundary будет слишком broad и должен быть rejected.

## Tests / checks run

- Прочитаны required project memory, reporting и Data QA files из assignment.
- Проверено, что target file не существовал before writing.
- Проверен pre-edit working tree status.
- Code tests, LLM calls, network calls, dependency installs, migrations и destructive commands не запускались.

## Suggested next step

Parent должен назначить critique/review owner для этого plan. Если plan будет accepted, первый implementation task должен быть только deterministic report-stage preflight artifact and validators, с LLM calls и rendering still blocked.
