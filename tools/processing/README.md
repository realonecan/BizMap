# Processing Tools

## Yandex Raw Handoff Wrapper

`yandex_raw_handoff.py` converts fresh capped Yandex JSON exports into Phase 0 raw-handoff artifacts:

- `raw_businesses.parquet`
- `raw_reviews.parquet`
- `manifest.json`
- `validation.json`

Sanitized example:

```bash
python tools/processing/yandex_raw_handoff.py \
  --summary local_yandex_scraper/scraper/runs/yandex/<run>.json \
  --businesses local_yandex_scraper/scraper/runs/yandex/<run>_restaurants.json \
  --reviews local_yandex_scraper/scraper/runs/yandex/<run>_restaurants_reviews.json \
  --output-dir <outside-repo-output-dir> \
  --max-reviewed-businesses-per-run 20
```

Do not commit generated raw handoff artifacts. Write them to a temporary or local data directory outside the repository unless the parent explicitly approves a tracked fixture.

The wrapper does not run the scraper, browser, or network. It only reads existing JSON exports, validates raw-handoff gates, sanitizes local paths, adds provenance/cap/date helper fields, and writes Parquet plus JSON metadata.
