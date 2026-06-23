# Project Brief

Last updated: 2026-06-23

## Purpose

BizMap helps entrepreneurs and business teams reduce early location-scouting risk by narrowing a selected district to a few evidence-backed micro-zones and explaining why those zones may or may not fit an eatery concept.

## Working Name

- Product name: BizMap.
- Secondary positioning/internal concept: "Региональный стратег".

## Product Framing

BizMap is a location intelligence and decision-support tool. It does not guarantee business success. It compares location options using geospatial, competitor, review, infrastructure, social, and activity signals, then generates an evidence-bound report with risks, opportunities, confidence, and offline validation steps.

## Goals

- Help users identify top 3-5 promising micro-zones inside a selected district.
- Explain market attractiveness, competitor saturation, demand/activity proxies, accessibility, customer pain opportunities, and risks.
- Make uncertainty visible through High / Medium / Low confidence labels.
- Generate structured Russian-first reports that are grounded in computed metrics.
- Prove the core logic first with quick-service / street-food style eateries in Tashkent.

## Non-Goals

- Guarantee success or revenue.
- Predict exact profit, rent affordability, or customer count.
- Approve loans or produce a production-grade bank risk score.
- Search every city or every business category in v1.
- Recommend opening anywhere inside a whole district.
- Let the LLM decide rankings without deterministic computed evidence.
- Let users configure scoring weights.
- Show exact numeric suitability scores to normal users in v1.

## Target Users

- V1: SMB entrepreneurs and business teams considering a new eatery location.
- Later: banks, analytics teams, regional organizations, and portfolio operators.

## Core Use Cases

- Select Tashkent and a district.
- Select an eatery profile.
- See top 3-5 recommended micro-zones inside that district.
- Compare recommended zones by strengths, risks, and confidence.
- Read a structured AI-generated report grounded in computed evidence.
- Use offline validation steps before renting or committing.

## V1 Eatery Profiles

- Quick-service / street food: lavash, shawarma, doner, burgers, hot dogs, chicken, small fast-casual chains, and similar high-convenience eateries. This is the first scoring proof profile.
- Coffee / bakery / desserts: coffee shops, cafe-bakeries, pastry shops, dessert cafes, and breakfast/brunch cafes.
- Cafe / casual dining: general cafes, bistros, small restaurants, and everyday sit-down dining.
- National / family / lunch-oriented eateries: osh/plov, shashlik, milliy taomlar, chaykhana-style, family restaurants, and lunch-heavy local food.

Secondary tags include pizza, chain, independent, delivery available, takeaway available, has seating, late-night / 24-7, budget / mid-market / premium, parking-sensitive, and family-oriented.

## V1 Workflow

1. User selects city. V1 city is Tashkent.
2. User selects district. The district limits the search area.
3. User selects eatery profile.
4. System generates comparable candidate micro-zones inside the district.
5. System scores each micro-zone using a layered scorecard.
6. System ranks top 3-5 zones.
7. LLM receives an evidence packet and returns structured JSON.
8. UI renders the map, ranked zones, comparative explanation, risks, confidence, and offline checks.

## First Proof Milestone

Generate one credible offline district eatery opportunity report before building a polished app.

Pilot scope:

- Tashkent.
- Yunusobod district.
- Quick-service / street-food profile.
- Candidate micro-zones inside the district.
- Top 3-5 ranked zones.
- Evidence packet for each zone.
- Structured LLM-generated report in Russian.

The proof passes only if the ranking is explainable, specific to the selected district, grounded in metrics, and useful enough for local human review.

## Constraints

- Long-running project context must be preserved in `docs/ai/`.
- Architecture decisions should be explicit and reversible where possible.
- Avoid hidden technical debt, unclear ownership, and undocumented business rules.
- Use evidence-bound reporting. The LLM explains computed facts and tradeoffs; it does not silently decide rankings.
- Keep suitability separate from confidence.
- Treat sparse non-critical data as lower confidence, not as opportunity.
- Use neutral user-facing language for sparse data, such as "limited available signal" or "requires field verification."
- Russian is the v1 report/UI language; Uzbek and English are later.

## Success Criteria

- The system ranks top 3-5 micro-zones inside a selected district.
- The report explains why each zone ranks high or low using evidence summaries.
- The report compares recommended zones against each other.
- The report includes confidence labels and offline validation steps.
- The system avoids hallucinated claims, exact revenue promises, and false precision.
- A person familiar with the district can judge the output as directionally useful.

## Out of Scope For Now

- All-city automatic best-location search.
- All Uzbekistan cities.
- All business categories.
- Exact revenue, profit, or customer count prediction.
- Rent optimization and available-property search.
- Permit, legal, zoning, or tax checks.
- Live mobility/footfall unless properly licensed.
- Production institutional analytics for banks.
- User-uploaded private financial data.
- Fully automated business-plan generation.

## Post-Proof Roadmap

1. Validate quick-service logic across several Tashkent districts.
2. Compare outputs with local knowledge and manual scouting.
3. Adjust internal weights, confidence rules, and evidence thresholds.
4. Add the other eatery profiles: coffee/bakery/desserts, cafe/casual dining, and national/family/lunch.
5. Build the interactive BizMap v1 app: wizard, map, ranked zones, report viewer, confidence/risk explanations.
6. Add institutional outputs later: exportable reports, district comparisons, portfolio analysis, and bank/organization-specific scoring.
7. Only then consider new verticals such as pharmacies, beauty/salons, grocery/minimarkets, or clinics. Each new vertical needs its own scoring model.

## Notes

See `decisions/ADR-0001-v1-scope-and-analysis-boundary.md` for accepted product and architecture decisions.
