# Validation Tools

## Yandex Export Validator

`validate_yandex_export.py` validates existing Yandex-like export JSON files without running the scraper, browser, Selenium, network, live canary, or scrape jobs.

Sanitized example:

```bash
python tools/validation/validate_yandex_export.py \
  --summary local_yandex_scraper/runs/yandex/<summary>.json \
  --businesses local_yandex_scraper/runs/yandex/<businesses>.json \
  --reviews local_yandex_scraper/runs/yandex/<reviews>.json \
  --expected-region-key yunusobod \
  --expected-category restaurants \
  --min-total-search-queries 42 \
  --reject-test-runs
```

Optional outputs:

```bash
python tools/validation/validate_yandex_export.py \
  --summary local_yandex_scraper/runs/yandex/<summary>.json \
  --businesses local_yandex_scraper/runs/yandex/<businesses>.json \
  --reviews local_yandex_scraper/runs/yandex/<reviews>.json \
  --json-output <validation-result>.json \
  --markdown-report docs/ai/data/yandex-current-export-validation-report.md
```

The validator reports `not_ready`, `ready_with_warnings`, or `ready_for_raw_handoff`. Bbox checks are coordinate plausibility checks only; downstream geospatial normalization must still polygon-filter points against the accepted Yunusobod boundary.
