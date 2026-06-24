#!/usr/bin/env python3
"""Wrap extracted OSM missing-layer GeoJSON outputs into ADR-0004 raw handoff artifacts."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
from shapely.geometry import mapping


SOURCE_FAMILY = "openstreetmap_like"
SOURCE_SIGNATURE = "local_osm_pipeline/"
SCHEMA_VERSION = "osm_missing_layers_handoff.v0.1"
HANDOFF_CONTRACT = "osm-poi-access-source-inventory-and-preprocessing-contract"
EXTRACTION_REPORT = "osm-missing-layers-extraction-report"
SOURCE_CRS = "EPSG:4326"
SOURCE_CRS_ASSUMPTION = "WGS84 lon/lat (EPSG:4326)"
PROJECTED_CRS = "EPSG:32642"
DEFAULT_EXTRACT_SCOPE = "tashkent_city_boundary"
INTERSECTION_PROXY_SEMANTICS = "derived_vertex_cluster_proxy_not_routing_topology"

ABSOLUTE_PATH_RE = re.compile(
    r"(^[A-Za-z]:[\\/])|(^\\\\)|(^/(?:Users|home|mnt|var|tmp|opt)/)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class DatasetSpec:
    raw_dataset: str
    input_filename: str
    output_filename: str
    required_columns: tuple[str, ...]
    source_layer: bool = True


DATASETS: tuple[DatasetSpec, ...] = (
    DatasetSpec(
        raw_dataset="raw_roads",
        input_filename="osm_roads_full_tags_tashkent.geojson",
        output_filename="raw_roads.geoparquet",
        required_columns=("source_feature_id", "osm_id", "source_tags_json"),
    ),
    DatasetSpec(
        raw_dataset="raw_buildings",
        input_filename="osm_buildings_full_tags_tashkent.geojson",
        output_filename="raw_buildings.geoparquet",
        required_columns=("source_feature_id", "osm_id", "source_tags_json"),
    ),
    DatasetSpec(
        raw_dataset="raw_pois",
        input_filename="osm_pois_tashkent.geojson",
        output_filename="raw_pois.geoparquet",
        required_columns=("source_feature_id", "osm_id", "source_tags_json"),
    ),
    DatasetSpec(
        raw_dataset="raw_pedestrian_infrastructure",
        input_filename="osm_pedestrian_infrastructure_tashkent.geojson",
        output_filename="raw_pedestrian_infrastructure.geoparquet",
        required_columns=("source_feature_id", "osm_id", "source_tags_json"),
    ),
    DatasetSpec(
        raw_dataset="raw_parking",
        input_filename="osm_parking_tashkent.geojson",
        output_filename="raw_parking.geoparquet",
        required_columns=("source_feature_id", "osm_id", "source_tags_json"),
    ),
    DatasetSpec(
        raw_dataset="raw_road_intersections",
        input_filename="osm_road_intersections_tashkent.geojson",
        output_filename="raw_road_intersections.geoparquet",
        required_columns=(
            "intersection_id",
            "source_road_refs_json",
            "degree_count",
            "road_class_summary_json",
            "derivation_algorithm",
            "tolerance_m",
            "metric_crs",
        ),
        source_layer=False,
    ),
)


class HandoffError(RuntimeError):
    """Raised when OSM missing-layer handoff cannot complete safely."""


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
            "Create Phase 0 ADR-0004 GeoParquet raw-handoff artifacts from "
            "six extracted local OSM candidate GeoJSON layers."
        )
    )
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--wrapper-run-id")
    parser.add_argument("--extract-scope", default=DEFAULT_EXTRACT_SCOPE)
    parser.add_argument("--source-freshness-status", default="feature_level_last_modified_not_available_from_osmnx_response")
    parser.add_argument("--source-use-status", default="unresolved_for_production")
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
        if looks_like_absolute_path(value) or "local_osm_pipeline" in value.lower() or "tashkent-osm-pipeline" in value.lower():
            return sanitize_path_string(value)
        return value
    if isinstance(value, dict):
        return {str(key): sanitize_value(child) for key, child in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [sanitize_value(item) for item in value]
    if hasattr(value, "tolist") and not isinstance(value, (str, bytes)):
        try:
            return sanitize_value(value.tolist())
        except (TypeError, ValueError):
            pass
    return value


def json_ready(value: Any) -> Any:
    value = sanitize_value(value)
    if value is None:
        return None
    if value is pd.NA:
        return None
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    if isinstance(value, (pd.Timestamp, datetime, date)):
        if pd.isna(value):
            return None
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): json_ready(child) for key, child in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_ready(child) for child in value]
    try:
        if not isinstance(value, (str, bytes)) and pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "item"):
        try:
            return json_ready(value.item())
        except (TypeError, ValueError):
            pass
    return value


def canonical_json(value: Any) -> str:
    return json.dumps(json_ready(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def raw_record_hash(source_row: dict[str, Any]) -> str:
    return sha256(canonical_json(source_row).encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    digest = sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except FileNotFoundError as exc:
        raise HandoffError(f"Input file not found: {sanitize_path_string(str(path))}") from exc
    return digest.hexdigest()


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


def is_present(value: Any) -> bool:
    if value is None:
        return False
    if value is pd.NA:
        return False
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return False
    if isinstance(value, str):
        return bool(value.strip())
    try:
        result = pd.isna(value)
        if isinstance(result, bool):
            return not result
    except (TypeError, ValueError):
        pass
    return True


def read_geojson(path: Path, spec: DatasetSpec) -> Any:
    try:
        import geopandas as gpd
    except ImportError as exc:
        raise HandoffError("geopandas is required to read OSM GeoJSON artifacts.") from exc

    try:
        gdf = gpd.read_file(path)
    except FileNotFoundError as exc:
        raise HandoffError(f"Input file not found: {sanitize_path_string(str(path))}") from exc
    except Exception as exc:  # pragma: no cover - exact driver errors vary by GDAL/Fiona/Pyogrio.
        raise HandoffError(f"Unable to read {spec.raw_dataset} GeoJSON {sanitize_path_string(str(path))}: {exc}") from exc
    return gdf


def source_row_for_hash(row: Any, geometry: Any, source_columns: list[str]) -> dict[str, Any]:
    properties = {column: json_ready(row[column]) for column in source_columns if column != "raw_record_hash"}
    return {
        "properties": properties,
        "geometry": json_ready(mapping(geometry)),
    }


def geometry_bounds(gdf: Any) -> list[float] | None:
    if len(gdf) == 0:
        return None
    minx, miny, maxx, maxy = [float(value) for value in gdf.total_bounds]
    return [round(minx, 6), round(miny, 6), round(maxx, 6), round(maxy, 6)]


def count_present_duplicates(series: pd.Series) -> tuple[int, int]:
    normalized = series.map(lambda value: canonical_json(value) if isinstance(value, (dict, list, tuple)) else str(json_ready(value)))
    present = normalized[series.map(is_present)]
    return int(len(series) - len(present)), int(present.duplicated().sum())


def validate_dataset(issues: IssueLog, spec: DatasetSpec, gdf: Any) -> dict[str, Any]:
    qa: dict[str, Any] = {
        "row_count": int(len(gdf)),
        "crs": str(gdf.crs) if gdf.crs is not None else None,
        "crs_epsg": int(gdf.crs.to_epsg()) if gdf.crs is not None and gdf.crs.to_epsg() else None,
        "geometry_type_counts": dict(sorted(Counter(str(value) for value in gdf.geometry.geom_type.dropna()).items())),
        "bounds": geometry_bounds(gdf),
    }
    if len(gdf) == 0:
        issues.add("blocker", f"{spec.raw_dataset}_empty", f"{spec.raw_dataset} has no rows.")

    if qa["crs_epsg"] != 4326:
        issues.add(
            "blocker",
            f"{spec.raw_dataset}_crs_not_epsg_4326",
            f"{spec.raw_dataset} must be EPSG:4326.",
            [str(qa["crs"])],
        )

    missing_columns = [column for column in spec.required_columns if column not in gdf.columns]
    if missing_columns:
        issues.add(
            "blocker",
            f"{spec.raw_dataset}_missing_required_columns",
            f"{spec.raw_dataset} is missing required columns.",
            missing_columns,
        )

    empty_count = int(gdf.geometry.is_empty.fillna(True).sum())
    invalid_count = int((~gdf.geometry.is_valid.fillna(False)).sum())
    qa["empty_geometry_count"] = empty_count
    qa["invalid_geometry_count"] = invalid_count
    if empty_count:
        issues.add("blocker", f"{spec.raw_dataset}_empty_geometries", f"{spec.raw_dataset} contains empty geometries.", [str(empty_count)])
    if invalid_count:
        issues.add("blocker", f"{spec.raw_dataset}_invalid_geometries", f"{spec.raw_dataset} contains invalid geometries.", [str(invalid_count)])

    if spec.source_layer:
        for key in ("source_feature_id", "osm_id"):
            if key in gdf.columns:
                missing, duplicates = count_present_duplicates(gdf[key])
                qa[f"missing_{key}_count"] = missing
                qa[f"duplicate_{key}_count"] = duplicates
                if missing:
                    issues.add("blocker", f"{spec.raw_dataset}_missing_{key}", f"{spec.raw_dataset} rows missing {key}.", [str(missing)])
                if duplicates:
                    issues.add("blocker", f"{spec.raw_dataset}_duplicate_{key}", f"{spec.raw_dataset} duplicate {key} values are not allowed.", [str(duplicates)])
        if "source_tags_json" in gdf.columns:
            missing_tags = int((~gdf["source_tags_json"].map(is_present)).sum())
            qa["missing_source_tags_json_count"] = missing_tags
            if missing_tags:
                issues.add(
                    "blocker",
                    f"{spec.raw_dataset}_missing_source_tags_json",
                    f"{spec.raw_dataset} must preserve full source tags in source_tags_json.",
                    [str(missing_tags)],
                )
    else:
        if "intersection_id" in gdf.columns:
            missing, duplicates = count_present_duplicates(gdf["intersection_id"])
            qa["missing_intersection_id_count"] = missing
            qa["duplicate_intersection_id_count"] = duplicates
            if missing:
                issues.add("blocker", "raw_road_intersections_missing_intersection_id", "Intersections missing intersection_id.", [str(missing)])
            if duplicates:
                issues.add("blocker", "raw_road_intersections_duplicate_intersection_id", "Duplicate intersection_id values are not allowed.", [str(duplicates)])

    if spec.raw_dataset == "raw_roads":
        polygon_count = sum(count for geom_type, count in qa["geometry_type_counts"].items() if geom_type in {"Polygon", "MultiPolygon"})
        qa["road_polygon_geometry_count"] = int(polygon_count)
        if polygon_count:
            issues.add(
                "warning",
                "raw_roads_polygon_highway_features",
                "Road full-tag source contains polygon highway features; keep as source-shaped records until feature logic chooses line-only semantics.",
                [str(polygon_count)],
            )
    elif spec.raw_dataset == "raw_buildings":
        non_polygon_count = sum(
            count for geom_type, count in qa["geometry_type_counts"].items() if geom_type not in {"Polygon", "MultiPolygon"}
        )
        qa["building_non_polygon_geometry_count"] = int(non_polygon_count)
        if non_polygon_count:
            issues.add(
                "warning",
                "raw_buildings_non_polygon_features",
                "Building full-tag source contains non-polygon records; footprint feature logic must filter or explicitly handle them.",
                [str(non_polygon_count)],
            )
    elif spec.raw_dataset == "raw_parking" and "raw_category_value" in gdf.columns:
        parking_nan_count = int(gdf["raw_category_value"].map(lambda value: isinstance(value, str) and value.strip().lower() == "nan").sum())
        parking_nan_count += int(gdf["raw_category_value"].map(lambda value: not isinstance(value, str) and not is_present(value)).sum())
        qa["parking_nan_raw_category_value_count"] = parking_nan_count
        if parking_nan_count:
            issues.add(
                "warning",
                "raw_parking_nan_category_helpers",
                "Parking source contains raw_category_value nan/null helper values; canonical raw keeps them but feature mapping must clean them.",
                [str(parking_nan_count)],
            )
    elif spec.raw_dataset == "raw_road_intersections":
        issues.add(
            "warning",
            "raw_road_intersections_proxy_semantics",
            "Road intersections are deterministic vertex-cluster proxies, not routing topology or travel-time graph evidence.",
        )

    return qa


def prepare_for_parquet(gdf: Any) -> Any:
    output = gdf.copy()
    for column in output.columns:
        if column == output.geometry.name:
            continue
        if output[column].dtype == "object":
            output[column] = output[column].map(
                lambda value: canonical_json(value) if isinstance(json_ready(value), (dict, list)) else json_ready(value)
            )
        else:
            output[column] = output[column].map(json_ready)
    return output


def add_wrapper_fields(gdf: Any, spec: DatasetSpec, input_ref: str, wrapper_run_id: str, args: argparse.Namespace) -> tuple[Any, dict[str, Any]]:
    output = gdf.copy()
    source_columns = [column for column in output.columns if column != output.geometry.name]
    source_rows = [
        source_row_for_hash(row, geometry, source_columns)
        for (_, row), geometry in zip(output.drop(columns=[output.geometry.name]).iterrows(), output.geometry)
    ]
    if "raw_record_hash" in output.columns and output["raw_record_hash"].map(is_present).all() and not output["raw_record_hash"].astype(str).duplicated().any():
        hash_values = [str(value) for value in output["raw_record_hash"]]
        hash_status = "preserved_from_extractor"
    else:
        hash_values = [raw_record_hash(source_row) for source_row in source_rows]
        hash_status = "generated_by_wrapper"

    duplicate_hash_count = int(pd.Series(hash_values).duplicated().sum())
    missing_hash_count = sum(1 for value in hash_values if not is_present(value))
    hash_qa = {
        "raw_record_hash_status": hash_status,
        "missing_raw_record_hash_count": missing_hash_count,
        "duplicate_raw_record_hash_count": duplicate_hash_count,
    }

    output["source_family"] = SOURCE_FAMILY
    output["source_signature"] = SOURCE_SIGNATURE
    output["raw_dataset"] = spec.raw_dataset
    output["raw_artifact_ref"] = input_ref
    output["raw_record_index"] = list(range(len(output)))
    output["raw_record_ref"] = [f"{input_ref}#/features/{index}" for index in range(len(output))]
    output["raw_record_hash"] = hash_values
    output["raw_record_hash_status"] = hash_status
    output["source_properties_json"] = [canonical_json(source_row["properties"]) for source_row in source_rows]
    output["source_geometry_type"] = output.geometry.geom_type
    output["source_crs_assumption"] = SOURCE_CRS_ASSUMPTION
    output["stored_geometry_crs"] = SOURCE_CRS
    output["projected_measurement_crs"] = PROJECTED_CRS
    output["extract_scope"] = args.extract_scope
    output["wrapper_run_id"] = wrapper_run_id
    output["source_freshness_status"] = args.source_freshness_status
    output["source_use_status"] = args.source_use_status
    output["canonical_handoff_status"] = "candidate_raw_handoff_pending_data_qa"
    output["feature_use_status"] = "blocked_until_data_qa_and_parent_acceptance"
    if spec.source_layer:
        output["raw_tags_preserved"] = True
        output["source_tag_payload_status"] = "preserved_in_source_tags_json"
    else:
        output["raw_tags_preserved"] = False
        output["source_tag_payload_status"] = "derived_layer_no_per_feature_osm_tags"
        output["derivation_semantics"] = INTERSECTION_PROXY_SEMANTICS
    return prepare_for_parquet(output), hash_qa


def write_geoparquet(path: Path, gdf: Any) -> None:
    try:
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise HandoffError("pyarrow is required to verify GeoParquet metadata.") from exc

    hits = dataframe_path_hits(pd.DataFrame(gdf.drop(columns=[gdf.geometry.name])), path.name)
    if hits:
        raise HandoffError(f"Absolute local paths found in {path.name} string fields: {hits[:5]}")
    try:
        gdf.to_parquet(path, index=False, schema_version="1.0.0")
    except TypeError:
        gdf.to_parquet(path, index=False)
    except Exception as exc:  # pragma: no cover - exact engine errors vary.
        raise HandoffError(f"Unable to write {path.name} as GeoParquet safely: {exc}") from exc
    metadata = pq.read_metadata(path).metadata or {}
    if b"geo" not in metadata:
        raise HandoffError(f"{path.name} missing GeoParquet geo metadata.")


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
        "extraction_report": EXTRACTION_REPORT,
        "wrapper_run_id": wrapper_run_id,
        "wrapped_at": datetime.now(tz=timezone.utc).replace(microsecond=0).isoformat(),
        "tool": "tools/processing/osm_missing_layers_handoff.py",
        "extract_scope": args.extract_scope,
        "source_use_status": args.source_use_status,
        "source_freshness_status": args.source_freshness_status,
        "source_crs_assumption": SOURCE_CRS_ASSUMPTION,
        "stored_geometry_crs": SOURCE_CRS,
        "projected_measurement_crs": PROJECTED_CRS,
        "input_artifacts": input_refs,
        "input_artifact_sha256": input_hashes,
        "output_artifacts": {spec.raw_dataset: spec.output_filename for spec in DATASETS}
        | {"manifest": "manifest.json", "validation": "validation.json"},
        "record_counts": {dataset: summary["row_count"] for dataset, summary in validation_summary.items()},
        "geometry_qa": validation_summary,
        "contract_refs": {
            "adr": "docs/ai/decisions/ADR-0004-shared-local-processing-format-and-runtime.md",
            "source_contract": "docs/ai/data/osm-poi-access-source-inventory-and-preprocessing-contract.md",
            "extraction_report": "docs/ai/data/osm-missing-layers-extraction-report.md",
        },
        "raw_tag_payload_status": {
            "source_layers": "preserved_in_source_tags_json",
            "raw_road_intersections": "derived_layer_no_per_feature_osm_tags",
        },
        "intersection_derivation_semantics": INTERSECTION_PROXY_SEMANTICS,
        "accepted_uses": [
            "Raw-handoff wrapper QA for extracted OSM candidate GeoJSON layers.",
            "Geometry/provenance/path-hygiene QA.",
            "Data QA review before any normalized feature-layer use.",
        ],
        "blocked_uses": [
            "Final scorecard scoring before Data QA and parent acceptance.",
            "User-facing access, walkability, parking, commercial-frontage, or demand claims.",
            "Treating missing/sparse OSM tags as absence on the ground.",
            "Merging OSM food POIs with Yandex businesses without duplicate/taxonomy policy.",
        ],
        "row_hash_policy": (
            "preserve unique extractor raw_record_hash when present; otherwise "
            "sha256(canonical_json(source_properties_and_geometry_before_wrapper_additions))"
        ),
    }


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def build_handoff(args: argparse.Namespace) -> dict[str, Any]:
    issues = IssueLog()
    wrapper_run_id = args.wrapper_run_id or "osm_missing_layers_handoff_v0_1"
    input_paths = {spec.raw_dataset: args.input_dir / spec.input_filename for spec in DATASETS}
    missing_inputs = [spec.input_filename for spec in DATASETS if not input_paths[spec.raw_dataset].exists()]
    if missing_inputs:
        for filename in missing_inputs:
            issues.add("blocker", "expected_input_file_missing", "Expected OSM extracted candidate input is missing.", [filename])
        return {"ok": False, "issues": issues.issues, "issue_counts": issues.counts()}

    input_refs = {dataset: sanitize_path_string(str(path)) for dataset, path in input_paths.items()}
    input_hashes = {dataset: file_sha256(path) for dataset, path in input_paths.items()}
    wrapped_outputs: dict[str, Any] = {}
    validation_summary: dict[str, Any] = {}

    for spec in DATASETS:
        gdf = read_geojson(input_paths[spec.raw_dataset], spec)
        validation_summary[spec.raw_dataset] = validate_dataset(issues, spec, gdf)
        wrapped, hash_qa = add_wrapper_fields(gdf, spec, input_refs[spec.raw_dataset], wrapper_run_id, args)
        validation_summary[spec.raw_dataset].update(hash_qa)
        if hash_qa["missing_raw_record_hash_count"] or hash_qa["duplicate_raw_record_hash_count"]:
            issues.add(
                "blocker",
                f"{spec.raw_dataset}_raw_record_hash_not_unique",
                f"{spec.raw_dataset} raw_record_hash values must be present and unique after wrapping.",
                [str(hash_qa)],
            )
        wrapped_outputs[spec.raw_dataset] = wrapped

    manifest = build_manifest(args, wrapper_run_id, input_refs, input_hashes, validation_summary)
    validation = {
        "schema_version": SCHEMA_VERSION,
        "validated_at": datetime.now(tz=timezone.utc).replace(microsecond=0).isoformat(),
        "ok": not issues.has_blockers(),
        "issue_counts": issues.counts(),
        "issues": issues.issues,
        "gates": {
            "all_expected_input_files_present": not missing_inputs,
            "all_inputs_readable": True,
            "crs_epsg_4326": all(summary["crs_epsg"] == 4326 for summary in validation_summary.values()),
            "empty_geometries_absent": all(summary["empty_geometry_count"] == 0 for summary in validation_summary.values()),
            "invalid_geometries_absent": all(summary["invalid_geometry_count"] == 0 for summary in validation_summary.values()),
            "required_ids_present_unique": not any(
                any(summary.get(key, 0) for key in summary if key.startswith("missing_") or key.startswith("duplicate_"))
                for summary in validation_summary.values()
            ),
            "raw_record_hash_present_unique": not any(
                summary["missing_raw_record_hash_count"] or summary["duplicate_raw_record_hash_count"]
                for summary in validation_summary.values()
            ),
            "row_counts_in_manifest": True,
            "source_tags_preserved_for_source_layers": True,
            "intersection_derivation_metadata_present": True,
            "path_hygiene": True,
        },
    }

    path_hits = absolute_path_hits(manifest, "manifest") + absolute_path_hits(validation, "validation")
    for dataset, gdf in wrapped_outputs.items():
        path_hits.extend(dataframe_path_hits(pd.DataFrame(gdf.drop(columns=[gdf.geometry.name])), dataset))
    if path_hits:
        issues.add("blocker", "absolute_path_after_wrapping", "Absolute local paths remain in wrapped outputs.", path_hits)
        validation["ok"] = False
        validation["issue_counts"] = issues.counts()
        validation["issues"] = issues.issues
        validation["gates"]["path_hygiene"] = False

    if issues.has_blockers():
        return {
            "ok": False,
            "issues": issues.issues,
            "issue_counts": issues.counts(),
            "validation_summary": validation_summary,
        }

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    for spec in DATASETS:
        write_geoparquet(output_dir / spec.output_filename, wrapped_outputs[spec.raw_dataset])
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
    except HandoffError as exc:
        result = {
            "ok": False,
            "issues": [{"severity": "blocker", "code": "osm_missing_layers_handoff_error", "message": str(exc), "examples": []}],
            "issue_counts": {"blockers": 1, "warnings": 0, "info": 0},
        }
    if args.print_json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        status = "ok" if result.get("ok") else "failed"
        print(f"OSM missing-layers handoff {status}")
        for dataset, count in result.get("record_counts", {}).items():
            print(f"  {dataset}: {count}")
        for issue in result.get("issues", [])[:20]:
            print(f"  [{issue['severity']}] {issue['code']}: {issue['message']}")
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
