# ADR-0001: V1 Scope and Analysis Boundary

Date: 2026-06-23
Status: Accepted

## Context

BizMap started as a broad idea for city/regional location analysis: not just showing objects on a map, but explaining competitor concentration, demand signals, district activity, customer pain points, and opportunities for new business locations.

The concept can easily sprawl into all cities, all categories, predictive revenue, bank scoring, and generic AI advice. That would create technical debt and misleading product claims before the logic is proven.

## Decision

V1 is a narrow location decision-support product:

- Product name: BizMap.
- Secondary positioning/internal concept: "Региональный стратег".
- First city: Tashkent.
- First user: SMB entrepreneurs and business teams.
- Later users: banks, analytics teams, regional organizations, and portfolio operators.
- First vertical: eateries.
- First proof profile: quick-service / street-food style eateries.
- User flow: city -> district -> eatery profile -> generated top micro-zones -> evidence-bound report.
- District is a user-selected search boundary, not the final recommendation unit.
- BizMap ranks top 3-5 candidate micro-zones inside the selected district.
- Ranking is relative within the selected district, not an absolute guarantee that a zone is objectively good.

## Eatery Profiles

Accepted v1 analysis profiles:

- Quick-service / street food.
- Coffee / bakery / desserts.
- Cafe / casual dining.
- National / family / lunch-oriented eateries.

Secondary tags, not top-level profiles:

- Pizza.
- Chain.
- Independent.
- Delivery available.
- Takeaway available.
- Has seating.
- Late-night / 24-7.
- Budget / mid-market / premium.
- Parking-sensitive.
- Family-oriented.

## Scoring and Confidence

The system uses a deterministic layered scorecard for ranking. The LLM must not be the primary scoring engine.

Scorecard components:

- Demand and activity.
- Competition.
- Accessibility.
- Commercial environment.
- Customer pain opportunity.
- Risk penalties.
- Confidence.

Suitability and confidence are separate. Confidence must not be blended into suitability.

Users cannot configure score weights. Weights are internal system configuration. Learned/calibrated weights are future-only and require reliable outcome labels such as openings, closures, sales, visits, loan repayment, or expert-rated outcomes.

Normal users should not see exact numeric suitability scores in v1. The UI should show rank, recommendation level, confidence label, component badges, reasons, risks, and caveats.

Confidence labels:

- High confidence.
- Medium confidence.
- Low confidence.

Sparse non-critical data lowers confidence. User-facing language should be neutral, for example "limited available signal," "low data coverage," "requires field verification," or "recommendation should be treated as preliminary." The product should not say "we failed to collect data."

Critical blockers:

- Missing district geometry.
- Missing business/eatery location data.
- Inability to generate candidate micro-zones.

All other data gaps should lower confidence rather than fully blocking report generation.

## Data Direction

The intended v1 scorecard should use the full available data stack where possible:

- Businesses.
- Reviews.
- POIs/anchors.
- Mahalla boundaries.
- Mahalla social stats.
- Yandex attendance/activity where legally and technically usable.
- Roads.
- Road intersections.
- Pedestrian infrastructure.
- Buildings.
- Parking.

The raw data catalog is not the domain model. The analytical model should normalize raw data into micro-zones, scorecard components, evidence packets, and structured reports.

## LLM Report Boundary

The LLM generates a structured report from computed evidence. It may summarize, compare, explain tradeoffs, and list offline checks. It must not invent unsupported claims or silently decide rankings.

The report should return structured JSON first, rendered prose second.

Required report sections:

- Executive summary.
- Top 3-5 recommended zones.
- Why each zone ranks high.
- How the top zones differ.
- Competition picture.
- Demand/activity signals.
- Customer pain opportunities.
- Access, parking, and infrastructure risks.
- Confidence explanation.
- Offline validation checklist before renting.
- Caveats/disclaimers.

Review pain analysis must be aggregated at zone level. The default report should not name/shame individual competitors or expose raw review quotes.

## First Measurable Milestone

Before building the full interactive app, produce one offline pilot report:

- Tashkent.
- One selected district.
- Quick-service / street-food profile.
- Candidate micro-zones inside the district.
- Top 3-5 ranked zones.
- Evidence packet per zone.
- Structured Russian report.

The proof passes if the ranking is explainable, uses actual metrics, avoids generic advice, shows risks and confidence, and is judged directionally useful by someone familiar with the district.

## Post-Proof Roadmap

After the quick-service proof passes:

1. Validate quick-service logic across several Tashkent districts.
2. Compare outputs with local knowledge and manual scouting.
3. Adjust internal weights, confidence rules, and evidence thresholds.
4. Add the other eatery profiles one by one.
5. Build the interactive BizMap v1 app: wizard, map, ranked zones, report viewer, confidence/risk explanations.
6. Add institutional outputs later: exportable reports, district comparisons, portfolio analysis, and bank/organization-specific scoring.
7. Consider new verticals only after eatery logic is stable. Each new vertical needs its own scoring model.

## Rejected Options

- Whole district as the final recommendation unit: rejected because a district is too coarse and can mislead users.
- One best zone only: rejected because it creates false confidence; v1 ranks top 3-5 options.
- Automatic best place in the whole city: rejected for v1 because it expands scope too early.
- LLM as scoring engine: rejected because it would be inconsistent, hard to audit, and prone to hidden assumptions.
- User-configurable weights: rejected because it adds complexity and can produce bad decisions.
- Learned/ML weights in v1: rejected because outcome labels are not available yet.
- Exact numeric user-facing scores: rejected because they imply calibration and precision the system does not yet have.
- Delivery-focused eatery profile: rejected as a top-level v1 subtype; delivery/takeaway are secondary tags for physical locations.
- Competitor shaming with raw reviews: rejected; use aggregated pain themes.
- Thin data-only MVP: rejected as the intended model because all available data groups can matter; however, non-critical gaps lower confidence rather than block reports.

## Consequences

Positive:

- Scope is narrow enough to prove.
- Product claims are honest.
- Reports can be audited against computed evidence.
- Future agents have a clear boundary between scoring, confidence, and LLM explanation.

Negative:

- More analytical work is required before UI implementation.
- Scorecard design must be carefully validated.
- Data licensing and source quality can block production ingestion.

Follow-up work:

- Define quick-service scorecard v0.
- Define micro-zone generation method and catchment size.
- Define report JSON schema.
- Resolve data licensing.
- Choose first pilot district.

## Review

Revisit after the first quick-service pilot report is generated and reviewed.
