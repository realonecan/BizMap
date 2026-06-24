#!/usr/bin/env python3
"""Wrap local OSM road/building GeoJSON outputs into raw handoff artifacts."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from datetime import timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
from shapely.geometry import mapping


SOURCE_FAMILY = "openstreetmap_like"
SOURCE_SIGNATURE = "local_osm_pipeline/"
SCHEMA_VERSION = "osm_raw_handoff.v0.1"
HANDOFF_CONTRACT = "osm-poi-access-source-inventory-and-preprocessing-contract"
DISCOVERY_REPORT = "osm-local-pipeline-discovery-report"
PROJECTED_CRS = "EPSG:32642"
SOURCE_CRS_ASSUMPTION = "WGS84 lon/lat (EPSG:4326 assumed for GeoJSON without declared CRS)"
TASHKENT_PLAUSIBLE_BBOX = {
    "lat_min": 40.90,
    "lat_max": 41.60,
    "lon_min": 68.80,
    "lon_max": 69.70,
}

ABSOLUTE_PATH_RE = re.compile(
    r"(^[A-Za-z]:[\\/])|(^\\\\)|(^/(?:Users|home|mnt|var|tmp|opt)/)",
    re.IGNORECASE,
)


class OsmHandoffError(RuntimeError):
    """Raised when OSM raw handoff cannot complete safely."""


class IssueLog:
    def __init__(self) -> None:
        self.issues: list[dict[str, Any]] = []

    def add(self, severity: str, code: str, message: str, examples: list[str] | None = None) -> None:
        self.issues.append(
            {
                "severity": severity,
                "code": code,
                "message": message,
                "examples": examples[:10] if examples else [],
            }
        )

    def has_blockers(self) -> bool:
        return any(issue["severity"] == "blocker" for issue in self.issues)

    def counts(self) -> dict[str, int]:
        counts = Counter(issue["severity"] for issue in self.issues)
        return {
            "blockers": counts.get("blocker", 0),
            "warnings": counts.get("warning", 0),
            "info": counts.get("info", 0),
        }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Create Phase 0 OSM road/building raw-handoff GeoParquet artifacts "
            "from local Tashkent OSM pipeline GeoJSON outputs."
        )
    )
    parser.add_argument("--roads-geojson", required=True, type=Path)
    parser.add_argument("--buildings-geojson", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--wrapper-run-id")
    parser.add_argument("--extract-scope", default="tashkent_city_osm_pipeline")
    parser.add_argument("--source-freshness")
    parser.add_argument("--print-json", action="store_true")
    return parser.parse_args(argv)


def looks_like_absolute_path(value: str) -> bool:
    return bool(ABSOLUTE_PATH_RE.search(value.strip()))


def sanitize_path_string(value: str) -> str:
    normalized = value.replace("\\", "/")
    lowered = normalized.lower()
    for marker in ("local_osm_pipeline/", "tashkent-osm-pipeline/"):
        index = lowered.find(marker)
        if index >= 0:
            return SOURCE_SIGNATURE + normalized[index + len(marker) :].lstrip("/")
    if looks_like_absolute_path(value):
        return SOURCE_SIGNATURE + Path(normalized).name
    return normalized


def sanitize_value(value: Any) -> Any:
    if isinstance(value, str):
        return sanitize_path_string(value) if looks_like_absolute_path(value) or "local_osm_pipeline" in value.lower() else value
    if isinstance(value, list):
        return [sanitize_value(item) for item in value]
    if isinstance(value, dict):
        return {key: sanitize_value(child) for key, child in value.items()}
    return value


def iter_strings(value: Any, path: str = "$") -> Iterable[tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, child in value.items():
            yield from iter_strings(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from iter_strings(child, f"{path}[{index}]")


def absolute_path_hits(value: Any, label: str) -> list[str]:
    return [path for path, text in iter_strings(value, label) if looks_like_absolute_path(text)]


def dataframe_path_hits(dataframe: pd.DataFrame, label: str) -> list[str]:
    hits: list[str] = []
    object_columns = [column for column in dataframe.columns if dataframe[column].dtype == "object"]
    for column in object_columns:
        for index, value in dataframe[column].items():
            if isinstance(value, str) and looks_like_absolute_path(value):
                hits.append(f"{label}[{index}].{column}")
                if len(hits) >= 20:
                    return hits
    return hits


def json_ready(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    if value is pd.NA:
        return None
    try:
        if not isinstance(value, (str, bytes, list, tuple, dict)) and pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "item"):
        try:
            return json_ready(value.item())
        except (TypeError, ValueError):
            pass
    if isinstance(value, dict):
        return {str(key): json_ready(child) for key, child in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_ready(child) for child in value]
    return sanitize_value(value)


def canonical_json(value: Any) -> str:
    return json.dumps(json_ready(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def file_sha256(path: Path) -> str:
    digest = sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except FileNotFoundError as exc:
        raise OsmHandoffError(f"Input file not found: {path}") from exc
    return digest.hexdigest()


def raw_record_hash(source_row: dict[str, Any]) -> str:
    return sha256(canonical_json(source_row).encode("utf-8")).hexdigest()


def read_geojson(path: Path, dataset_name: str) -> Any:
    try:
        import geopandas as gpd
    except ImportError as exc:
        raise OsmHandoffError("geopandas is required to read OSM GeoJSON artifacts.") from exc

    try:
        gdf = gpd.read_file(path)
    except FileNotFoundError as exc:
        raise OsmHandoffError(f"Input file not found: {path}") from exc
    except Exception as exc:  # pragma: no cover - exact driver errors vary.
        raise OsmHandoffError(f"Unable to read {dataset_name} GeoJSON: {path}: {exc}") from exc

    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")
    else:
        gdf = gdf.to_crs("EPSG:4326")
    return gdf


def validate_dataset(
    issues: IssueLog,
    gdf: Any,
    dataset_name: str,
    required_columns: list[str],
    allowed_geometry_types: set[str],
) -> dict[str, Any]:
    if len(gdf) == 0:
        issues.add("blocker", f"{dataset_name}_empty", f"{dataset_name} has no rows.")

    missing_columns = [column for column in required_columns if column not in gdf.columns]
    if missing_columns:
        issues.add(
            "blocker",
            f"{dataset_name}_missing_required_columns",
            f"{dataset_name} is missing required simplified pipeline columns.",
            missing_columns,
        )
        return {
            "row_count": int(len(gdf)),
            "geometry_type_counts": {},
            "empty_geometry_count": None,
            "invalid_geometry_count": None,
            "duplicate_osm_id_count": None,
            "bounds": None,
        }

    geometry_types = Counter(str(value) for value in gdf.geometry.geom_type.dropna())
    unsupported_types = sorted(set(geometry_types) - allowed_geometry_types)
    if unsupported_types:
        issues.add(
            "blocker",
            f"{dataset_name}_unsupported_geometry_type",
            f"{dataset_name} contains unsupported geometry types.",
            unsupported_types,
        )

    empty_count = int(gdf.geometry.is_empty.fillna(True).sum())
    if empty_count:
        issues.add("blocker", f"{dataset_name}_empty_geometries", f"{dataset_name} contains empty geometries.", [str(empty_count)])

    invalid_count = int((~gdf.geometry.is_valid.fillna(False)).sum())
    if invalid_count:
        issues.add(
            "warning",
            f"{dataset_name}_invalid_geometries",
            f"{dataset_name} contains invalid geometries; wrapper preserves source geometry and records this for QA.",
            [str(invalid_count)],
        )

    missing_osm_id = int(gdf["osm_id"].isna().sum()) if "osm_id" in gdf.columns else 0
    if missing_osm_id:
        issues.add("blocker", f"{dataset_name}_missing_osm_id", f"{dataset_name} rows missing osm_id.", [str(missing_osm_id)])

    duplicate_osm_id = int(gdf["osm_id"].astype(str).duplicated().sum()) if "osm_id" in gdf.columns else 0
    if duplicate_osm_id:
        issues.add(
            "warning",
            f"{dataset_name}_duplicate_osm_id",
            f"{dataset_name} has duplicate osm_id values; raw_record_ref/raw_record_hash remain row-level unique.",
            [str(duplicate_osm_id)],
        )

    minx, miny, maxx, maxy = [float(value) for value in gdf.total_bounds]
    if (
        minx < TASHKENT_PLAUSIBLE_BBOX["lon_min"]
        or maxx > TASHKENT_PLAUSIBLE_BBOX["lon_max"]
        or miny < TASHKENT_PLAUSIBLE_BBOX["lat_min"]
        or maxy > TASHKENT_PLAUSIBLE_BBOX["lat_max"]
    ):
        issues.add(
            "warning",
            f"{dataset_name}_bounds_outside_tashkent_plausible_bbox",
            f"{dataset_name} bounds extend outside broad Tashkent plausibility bbox.",
            [str([round(minx, 6), round(miny, 6), round(maxx, 6), round(maxy, 6)])],
        )

    return {
        "row_count": int(len(gdf)),
        "geometry_type_counts": dict(sorted(geometry_types.items())),
        "empty_geometry_count": empty_count,
        "invalid_geometry_count": invalid_count,
        "duplicate_osm_id_count": duplicate_osm_id,
        "missing_osm_id_count": missing_osm_id,
        "bounds": [round(minx, 6), round(miny, 6), round(maxx, 6), round(maxy, 6)],
    }


def source_row_for_hash(row: Any, geometry: Any, columns: list[str]) -> dict[str, Any]:
    properties = {column: json_ready(row[column]) for column in columns}
    return {
        "properties": properties,
        "geometry": json_ready(mapping(geometry)),
    }


def wrap_dataset(
    gdf: Any,
    dataset_name: str,
    raw_dataset: str,
    input_ref: str,
    wrapper_run_id: str,
    args: argparse.Namespace,
) -> Any:
    output = gdf.copy()
    source_columns = [column for column in output.columns if column != output.geometry.name]
    source_rows = [
        source_row_for_hash(row, geometry, source_columns)
        for (_, row), geometry in zip(output.drop(columns=[output.geometry.name]).iterrows(), output.geometry)
    ]

    output["source_family"] = SOURCE_FAMILY
    output["source_signature"] = SOURCE_SIGNATURE
    output["raw_dataset"] = raw_dataset
    output["raw_artifact_ref"] = input_ref
    output["raw_record_index"] = list(range(len(output)))
    output["raw_record_ref"] = [f"{input_ref}#/features/{index}" for index in range(len(output))]
    output["raw_record_hash"] = [raw_record_hash(source_row) for source_row in source_rows]
    output["source_properties_json"] = [canonical_json(source_row["properties"]) for source_row in source_rows]
    output["source_geometry_type"] = output.geometry.geom_type
    output["source_crs_assumption"] = SOURCE_CRS_ASSUMPTION
    output["projected_measurement_crs"] = PROJECTED_CRS
    output["extract_scope"] = args.extract_scope
    output["wrapper_run_id"] = wrapper_run_id
    output["source_freshness"] = args.source_freshness
    output["source_use_status"] = "unresolved_for_production"
    output["raw_tags_preserved"] = False
    output["source_tags_json"] = None
    output["source_tag_payload_status"] = "not_preserved_in_simplified_pipeline_output"
    output["tag_limitation_caveat"] = (
        "The discovered local OSM road/building GeoJSON preserves simplified fields only; "
        "full OSM source tags must be recovered before final source-contract-compliant use."
    )
    if dataset_name == "roads":
        output["road_access_semantics_status"] = "not_available_in_simplified_output"
        output["feature_use_status"] = "qa_only_until_access_tags_or_parent_waiver"
    else:
        output["building_use_semantics_status"] = "simplified_proxy_only"
        output["feature_use_status"] = "qa_only_until_tag_coverage_or_parent_waiver"
    return output


def write_geoparquet(path: Path, gdf: Any) -> None:
    try:
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise OsmHandoffError("pyarrow is required to verify GeoParquet metadata.") from exc

    hits = dataframe_path_hits(pd.DataFrame(gdf.drop(columns=[gdf.geometry.name])), path.name)
    if hits:
        raise OsmHandoffError(f"Absolute local paths found in {path.name} string fields: {hits[:5]}")

    try:
        gdf.to_parquet(path, index=False, schema_version="1.0.0")
    except TypeError:
        gdf.to_parquet(path, index=False)
    except Exception as exc:  # pragma: no cover - exact engine errors vary.
        raise OsmHandoffError(f"Unable to write GeoParquet safely: {exc}") from exc

    metadata = pq.read_metadata(path).metadata or {}
    if b"geo" not in metadata:
        raise OsmHandoffError(f"{path.name} missing GeoParquet geo metadata.")


def build_manifest(
    args: argparse.Namespace,
    wrapper_run_id: str,
    input_refs: dict[str, str],
    input_hashes: dict[str, str],
    validation_summary: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "source_family": SOURCE_FAMILY,
        "source_signature": SOURCE_SIGNATURE,
        "handoff_contract": HANDOFF_CONTRACT,
        "discovery_report": DISCOVERY_REPORT,
        "wrapper_run_id": wrapper_run_id,
        "wrapped_at": pd.Timestamp.now(tz=timezone.utc).replace(microsecond=0).isoformat(),
        "tool": "tools/processing/osm_raw_handoff.py",
        "extract_scope": args.extract_scope,
        "source_freshness": args.source_freshness,
        "source_use_status": "unresolved_for_production",
        "source_crs_assumption": SOURCE_CRS_ASSUMPTION,
        "stored_geometry_crs": "EPSG:4326",
        "projected_measurement_crs": PROJECTED_CRS,
        "input_artifacts": input_refs,
        "input_artifact_sha256": input_hashes,
        "output_artifacts": {
            "raw_roads": "raw_roads.geoparquet",
            "raw_buildings": "raw_buildings.geoparquet",
            "manifest": "manifest.json",
            "validation": "validation.json",
        },
        "record_counts": {
            "roads": validation_summary["roads"]["row_count"],
            "buildings": validation_summary["buildings"]["row_count"],
        },
        "geometry_qa": {
            "roads": validation_summary["roads"],
            "buildings": validation_summary["buildings"],
        },
        "contract_refs": {
            "adr": "docs/ai/decisions/ADR-0004-shared-local-processing-format-and-runtime.md",
            "source_contract": "docs/ai/data/osm-poi-access-source-inventory-and-preprocessing-contract.md",
            "discovery_report": "docs/ai/data/osm-local-pipeline-discovery-report.md",
        },
        "raw_tag_payload_status": "not_preserved_in_simplified_pipeline_outputs",
        "raw_tag_limitation": (
            "Current local OSM pipeline road/building GeoJSON contains simplified properties only. "
            "This handoff is suitable for wrapper/path/geometry QA and limited proxy planning, not final access/building-use semantics."
        ),
        "enabled_raw_datasets": ["raw_roads", "raw_buildings"],
        "disabled_raw_datasets": [
            "raw_pois",
            "raw_road_intersections",
            "raw_pedestrian_infrastructure",
            "raw_parking",
        ],
        "accepted_uses": [
            "Raw-handoff wrapper QA for discovered road/building artifacts.",
            "Geometry/provenance/path-hygiene QA.",
            "Limited H3/catchment feature dry-run planning after Data QA acceptance.",
        ],
        "blocked_uses": [
            "Final scorecard scoring.",
            "User-facing access, walkability, parking, or commercial-frontage claims.",
            "Road access semantics without recovered access/oneway/service tags.",
            "Building-use or ground-floor retail claims from simplified building_type alone.",
            "POI, pedestrian, parking, or intersection features; no artifacts were discovered for those groups.",
        ],
        "row_hash_policy": "sha256(canonical_json(source_properties_and_geometry_before_wrapper_additions))",
    }


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def build_handoff(args: argparse.Namespace) -> dict[str, Any]:
    issues = IssueLog()
    wrapper_run_id = args.wrapper_run_id or "osm_raw_handoff_v0_1"
    input_refs = {
        "roads": sanitize_path_string(str(args.roads_geojson)),
        "buildings": sanitize_path_string(str(args.buildings_geojson)),
    }
    input_hashes = {
        "roads": file_sha256(args.roads_geojson),
        "buildings": file_sha256(args.buildings_geojson),
    }

    roads = read_geojson(args.roads_geojson, "roads")
    buildings = read_geojson(args.buildings_geojson, "buildings")
    validation_summary = {
        "roads": validate_dataset(
            issues,
            roads,
            "roads",
            ["osm_id", "road_type", "road_name", "is_main_road"],
            {"LineString", "MultiLineString"},
        ),
        "buildings": validate_dataset(
            issues,
            buildings,
            "buildings",
            ["osm_id", "building_type", "building_area_m2"],
            {"Polygon", "MultiPolygon"},
        ),
    }
    issues.add(
        "warning",
        "source_tags_not_preserved",
        "Discovered road/building GeoJSON outputs contain simplified fields only; full OSM tags are not preserved.",
    )
    issues.add(
        "warning",
        "missing_osm_layers",
        "POI, pedestrian infrastructure, parking, and road-intersection artifacts were not discovered and remain disabled.",
    )

    if issues.has_blockers():
        return {
            "ok": False,
            "issues": issues.issues,
            "issue_counts": issues.counts(),
            "validation_summary": validation_summary,
        }

    roads_wrapped = wrap_dataset(roads, "roads", "raw_roads", input_refs["roads"], wrapper_run_id, args)
    buildings_wrapped = wrap_dataset(
        buildings,
        "buildings",
        "raw_buildings",
        input_refs["buildings"],
        wrapper_run_id,
        args,
    )
    manifest = build_manifest(args, wrapper_run_id, input_refs, input_hashes, validation_summary)
    path_hits = (
        absolute_path_hits(manifest, "manifest")
        + dataframe_path_hits(pd.DataFrame(roads_wrapped.drop(columns=[roads_wrapped.geometry.name])), "roads")
        + dataframe_path_hits(pd.DataFrame(buildings_wrapped.drop(columns=[buildings_wrapped.geometry.name])), "buildings")
    )
    if path_hits:
        issues.add("blocker", "absolute_path_after_wrapping", "Absolute local paths remain in wrapped outputs.", path_hits)
        return {
            "ok": False,
            "issues": issues.issues,
            "issue_counts": issues.counts(),
            "validation_summary": validation_summary,
        }

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    write_geoparquet(output_dir / "raw_roads.geoparquet", roads_wrapped)
    write_geoparquet(output_dir / "raw_buildings.geoparquet", buildings_wrapped)

    validation = {
        "schema_version": SCHEMA_VERSION,
        "validated_at": pd.Timestamp.now(tz=timezone.utc).replace(microsecond=0).isoformat(),
        "ok": not issues.has_blockers(),
        "issue_counts": issues.counts(),
        "issues": issues.issues,
        "gates": {
            "required_columns_present": True,
            "row_counts_positive": validation_summary["roads"]["row_count"] > 0 and validation_summary["buildings"]["row_count"] > 0,
            "geometry_types_supported": True,
            "empty_geometries_absent": (
                validation_summary["roads"]["empty_geometry_count"] == 0
                and validation_summary["buildings"]["empty_geometry_count"] == 0
            ),
            "manifest_path_hygiene": True,
            "geo_artifact_type": "geoparquet",
            "raw_tags_preserved": False,
            "simplified_tag_limitation_visible": True,
        },
    }
    write_json(output_dir / "manifest.json", manifest)
    write_json(output_dir / "validation.json", validation)

    return {
        "ok": True,
        "output_dir": str(output_dir),
        "output_artifacts": manifest["output_artifacts"],
        "record_counts": manifest["record_counts"],
        "issue_counts": issues.counts(),
        "issues": issues.issues,
    }


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        result = build_handoff(args)
    except OsmHandoffError as exc:
        result = {
            "ok": False,
            "issues": [
                {
                    "severity": "blocker",
                    "code": "osm_handoff_error",
                    "message": str(exc),
                    "examples": [],
                }
            ],
            "issue_counts": {"blockers": 1, "warnings": 0, "info": 0},
        }

    if args.print_json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        status = "ok" if result.get("ok") else "failed"
        print(f"OSM raw handoff {status}")
        if result.get("record_counts"):
            print(f"  roads: {result['record_counts']['roads']}")
            print(f"  buildings: {result['record_counts']['buildings']}")
        for issue in result.get("issues", [])[:20]:
            print(f"  [{issue['severity']}] {issue['code']}: {issue['message']}")
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
