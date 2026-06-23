# ADR-0002: Quick-Service Pilot Scorecard

Date: 2026-06-23
Status: Accepted

## Context

The first BizMap proof must show that the system can rank useful micro-zones inside one district for one eatery profile. The accepted pilot is Yunusobod, Tashkent, focused on quick-service / street-food style eateries.

The main scoring risk is oversimplifying competition. For quick-service, nearby food businesses can prove demand and create a destination effect, but too many direct competitors can also create saturation. The scorecard must capture this dual effect.

## Decision

The first pilot district is Yunusobod, Tashkent.

The pilot output should include:

- Top 5 micro-zones inside Yunusobod.
- Evidence table per zone.
- Structured AI report JSON.
- Readable Russian report.
- Manual/local validation checklist.

## Geography

Use a hybrid geography model:

- Yunusobod district GeoJSON defines the district boundary.
- Mahalla GeoJSONs provide context, labels, social stats, and reporting summaries.
- H3/grid micro-zones are the actual scoring and ranking units.

For the first pilot:

- Candidate unit: H3/grid cell.
- Catchment assumption: 500m around each candidate cell/center.
- Candidate cells must be inside the Yunusobod district boundary.
- Exact H3 resolution remains open and should be chosen after inspecting density.
- Final top 5 zones must be geographically distinct. Score all candidates first, then deduplicate near-overlapping high-ranking candidates.

## Scorecard Components

Accepted quick-service scorecard v0 components:

- Demand and activity.
- Competition balance.
- Access and convenience.
- Commercial environment.
- Customer pain opportunity.
- Risk penalties.
- Confidence.

Accepted starting weights:

| Component | Starting Weight |
| --- | ---: |
| Demand and activity | 0.30 |
| Competition balance | 0.25 |
| Access and convenience | 0.25 |
| Commercial environment | 0.10 |
| Customer pain opportunity | 0.10 |

Risk penalties apply separately after positive scoring. Confidence is separate and must not be blended into suitability.

## Competition and Cluster Rule

Do not implement one naive competition score.

Use separate sub-signals:

- `food_cluster_signal`: positive evidence that the zone already attracts food demand, capped so unlimited density is not rewarded.
- `direct_saturation_penalty`: negative pressure from too many direct quick-service competitors.
- `chain_pressure_penalty`: risk/pressure from strong chain dominance nearby.
- `differentiation_opportunity`: positive opportunity where demand is credible and nearby competitors show aggregated, addressable pain points.

Accepted rule:

> BizMap should look for proven demand plus manageable competition plus a clear differentiation opportunity, not simply low competition.

Interpretation cases:

- Few eateries plus weak anchors: weak signal or low confidence.
- Few eateries plus strong anchors: possible whitespace, but needs field verification.
- Medium food cluster plus strong anchors plus manageable direct competition: preferred v0 pattern.
- Many eateries plus strong anchors: potentially viable, but competition risk rises.
- Many direct quick-service competitors plus strong chains: strong saturation risk.
- Many weak competitors plus strong demand/access: possible differentiation opportunity.

## Rejected Options

- Score whole mahallas as the final recommendation unit: rejected because mahallas can still hide street-level variation.
- Use H3/grid without mahalla context: rejected because mahallas are useful for labels, social context, and explanation.
- Return overlapping top 5 cells from the same cluster: rejected because the user needs distinct alternatives.
- Treat all competitors as bad: rejected because food clusters can prove demand.
- Treat all clusters as good: rejected because direct saturation and chain pressure can make entry risky.
- Treat low competition as automatic opportunity: rejected because it may indicate weak demand or low data coverage.
- Count weak competitor reviews as opportunity without demand/access support: rejected because pain themes alone do not create demand.

## Consequences

Positive:

- The first pilot has a concrete district and output format.
- Mahalla context and micro-zone precision are both preserved.
- The scorecard avoids the most dangerous competition simplification.
- Future implementation agents have clear sub-signals to compute.

Negative:

- More metrics are needed than a simple competitor count.
- Exact thresholds cannot be chosen until sample data distributions are inspected.
- Deduplication adds another rule that must be tested visually.

Follow-up work:

- Choose H3 resolution.
- Define top-zone geographic deduplication distance.
- Define evidence packet fields for each scorecard component.
- Define formulas/thresholds for food cluster, saturation, chain pressure, and differentiation opportunity.
- Build the structured report JSON schema.

## Review

Revisit after the first Yunusobod pilot report is generated and manually reviewed.
