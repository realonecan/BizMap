# Research: Food Cluster and Competition Scoring

Date: 2026-06-23
Owner: Parent agent
Status: Accepted as initial research input

## Question

For quick-service / street-food location scoring, should existing food clusters be rewarded, penalized, or modeled in a more nuanced way?

## Sources

- NBER working paper on Milan restaurant agglomeration and differentiation: https://www.nber.org/system/files/working_papers/w29663/w29663.pdf
- Placer.ai retail site selection guide, competitive landscape section: https://www.placer.ai/guides/retail-site-selection
- Virginia Tech restaurant site selection study: https://vtechworks.lib.vt.edu/bitstreams/2554f84c-d0b5-4e4b-90e2-38c91fe5a593/download
- Andres Sevtsuk, "Location and Agglomeration": https://journals.sagepub.com/doi/10.1177/0739456X14550401

## Findings

- Restaurant and food-service agglomeration has a dual effect: clusters can attract more consumers to an area, but they also increase direct competitive pressure.
- The Milan restaurant study describes spatial agglomeration as beneficial for attracting consumers while also increasing competition from nearby rivals. It also finds evidence that restaurants respond to greater agglomeration by differentiating on price, quality, and cuisine.
- Retail site-selection guidance treats both extremes as risky: too much competition can suppress opportunity, while very little competition can indicate weak demand.
- Restaurant site selection literature treats position/site factors and competition as major decision factors, not as simple one-direction signals.
- Dense food clusters should therefore be interpreted as evidence that a zone may already attract food demand, not as automatic proof that another quick-service business should enter.

## Implications

- BizMap should not calculate a single naive `competition_score`.
- Quick-service scoring should separate:
  - food demand proof,
  - direct saturation,
  - chain pressure,
  - differentiation opportunity.
- The model should reward proven food demand up to a point, then penalize oversaturation.
- Low competition is only attractive when supported by strong anchors, access, social/activity signals, or another credible demand proxy.
- Weak competitor reviews are only an opportunity when the zone also has credible demand and access.

## Accepted V0 Rule

Best quick-service zones are not empty zones. Best zones show demand signals, anchors, movement, and food activity while avoiding extreme direct saturation and showing a clear differentiation opportunity.

Practical cases:

- Few eateries plus weak anchors: weak signal or low confidence.
- Few eateries plus strong anchors: possible whitespace, requires field verification.
- Medium food cluster plus strong anchors plus manageable direct competition: preferred v0 pattern.
- Many eateries plus strong anchors: potentially viable, but competition risk rises.
- Many direct quick-service competitors plus strong chains: strong saturation risk.
- Many weak competitors plus strong demand/access: possible differentiation opportunity.

## Assumptions

- This research is applied first to the Yunusobod quick-service pilot.
- The model uses computed catchment metrics, not LLM intuition, to identify cluster and saturation signals.
- Exact thresholds will be calibrated from observed Yunusobod/Tashkent distributions.

## Gaps

- Exact direct competitor density thresholds.
- Exact chain pressure thresholds.
- How to normalize cluster density across dense vs sparse districts.
- How to weigh review pain themes when review volume is low.
- Whether actual visit/sales/outcome data later confirms the v0 curve.

## Recommended Next Step

Define the evidence packet fields for `food_cluster_signal`, `direct_saturation_penalty`, `chain_pressure_penalty`, and `differentiation_opportunity`.
