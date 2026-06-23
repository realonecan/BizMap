# Local Data Inventory Template

Last updated: 2026-06-23

## Purpose

Use this template to record local datasets that exist on a machine, such as GeoJSON files, scraped exports, or spreadsheets. Do not put real personal paths or sensitive source locations into this tracked template.

## Privacy Rule

Before recording real local paths in a committed file, get explicit approval. Prefer a local untracked file for machine-specific paths.

Suggested local filename:

```text
docs/ai/data/local-data-inventory.local.md
```

Do not create or commit that local file until source-control handling is agreed.

## Inventory Template

| Dataset | Local Path | Format | Owner | Status | Notes |
| --- | --- | --- | --- | --- | --- |
| Yunusobod district boundary | TODO | GeoJSON | Official geo/social owner | Available? | Do not fill in this tracked template with real paths. |
| Tashkent district boundaries | TODO | GeoJSON | Official geo/social owner | Available? |  |
| Mahalla boundaries | TODO | GeoJSON | Official geo/social owner | Available? |  |
| Mahalla social stats | TODO | CSV/XLSX/JSON? | Official geo/social owner | Available? |  |
| Yandex businesses export | TODO | CSV/JSON? | Yandex data owner | Available? |  |
| Yandex reviews export | TODO | CSV/JSON? | Yandex data owner | Available? |  |
| OSM extract | TODO | PBF/GeoJSON/JSON? | OSM data owner | Available? |  |

## Required Metadata Per Dataset

- Source name.
- Source date or scraped/extracted date.
- File format.
- Encoding if known.
- Coordinate reference system if geospatial.
- Coverage area.
- Known gaps.
- License/source-use notes.

