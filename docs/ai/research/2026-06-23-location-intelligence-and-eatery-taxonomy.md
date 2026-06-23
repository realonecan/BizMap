# Research: Location Intelligence and Tashkent Eatery Taxonomy

Date: 2026-06-23
Owner: Parent agent
Status: Accepted as initial research input

## Question

Is the BizMap concept directionally valid, and how should v1 frame eatery categories for Tashkent without pretending to predict business success?

## Sources

- Esri ArcGIS Business Analyst overview: https://www.esri.com/en-us/arcgis/products/arcgis-business-analyst/overview
- Esri ArcGIS Huff Model documentation: https://doc.esri.com/en/arcgis-pro/latest/tool-reference/business-analyst/understanding-huff-model.html
- World Bank Uzbekistan geospatial data press release, 2025-05-19: https://www.worldbank.org/en/news/press-release/2025/05/19/world-bank-to-support-uzbekistan-in-improving-geospatial-data-availability-and-use
- Yandex Maps API free-use terms: https://yandex.ru/dev/commercial/doc/en/
- Afisha.uz restaurant categories: https://www.afisha.uz/ru/restaurants
- GoldenPages cafe/fast-food category context: https://www.goldenpages.uz/en/rubrics/?Id=3478
- Tripadvisor Tashkent restaurant category context: https://www.tripadvisor.com/Restaurants-g293968-Tashkent_Tashkent_Province.html
- Safia Cafe & Bakery app listing/category context: https://play.google.com/store/apps/details?id=com.safiabakerycafe.app

## Findings

- Location intelligence and site-selection software is an established category. Esri Business Analyst positions itself around demographic, business, spending, trade-area, site-selection, and map-based decision analytics.
- The Huff Model supports the idea that retail attractiveness depends on distance, site attractiveness, and competing sites, but proper calibration requires outcome/customer/sales-like data. This supports deterministic, explainable scoring first and calibrated prediction later.
- Uzbekistan has a documented need for better geospatial data availability and use. The World Bank notes that limited reliable geospatial data can make it harder for businesses to assess risks and identify viable investment locations.
- Yandex Maps API terms create a material licensing/storage risk. The free terms prohibit storing API-derived data and prohibit changing API-derived data such as search result rankings. Production use needs legal/source-specific review.
- Local Tashkent food categories are not well represented by a generic "delivery-focused" top-level subtype. Public restaurant/category sources show distinct visible categories such as fast food, cafe, confectionery, coffee shop, pizzeria, restaurant, and national/local food.
- Delivery and takeaway exist, but for Tashkent they should be modeled as secondary tags/attributes for many physical venues, not as the primary v1 eatery profile.

## Implications

- BizMap should be framed as a decision-support and scouting-shortlist product, not as a guarantee of success.
- V1 should rank top micro-zones inside a selected district and explain evidence, confidence, and offline validation needs.
- The first scoring proof should use quick-service / street-food style eateries because they are location-sensitive and easier to validate with accessibility, competition, activity, and review signals.
- The v1 eatery taxonomy should use four analysis profiles:
  - Quick-service / street food.
  - Coffee / bakery / desserts.
  - Cafe / casual dining.
  - National / family / lunch-oriented eateries.
- Secondary tags should include pizza, chain, independent, delivery available, takeaway available, has seating, late-night / 24-7, budget / mid-market / premium, parking-sensitive, and family-oriented.

## Assumptions

- Tashkent is the first city.
- Russian is the first user/report language.
- Available data can include businesses, reviews, POIs, mahallas, social stats, attendance/activity, roads, intersections, pedestrian infrastructure, buildings, and parking.
- The system can create micro-zones inside a district from geometry.

## Gaps

- Exact source licenses and storage rights for every intended raw data source.
- Exact source coverage and freshness by district.
- Exact mapping from raw categories to eatery profiles and secondary tags.
- Exact scorecard weights, thresholds, and confidence floors.
- Outcome labels for future calibration, such as sales, closures, visits, or local expert scores.

## Recommended Next Step

Draft the quick-service scorecard v0 and structured evidence packet, then validate it with one offline report for a selected Tashkent district.
