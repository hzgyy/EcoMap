"""Replaceable local data access; the UI never reads CSV or calls iNaturalist."""

import json
import math
from functools import lru_cache
from pathlib import Path

import pandas as pd

from .config import load_config
from .preprocessing import REQUIRED_COLUMNS, clean_observations


def empty_observations():
    """Return an empty frame with the derived observation columns."""
    return clean_observations(pd.DataFrame(columns=sorted(REQUIRED_COLUMNS), dtype="string"))


def load_study_areas(path):
    """Return the study areas from a validated configuration."""
    return load_config(path)["areas"]


def load_manifest(directory):
    """Read the snapshot manifest, or return None if no snapshot exists."""
    directory = Path(directory)
    if (directory / ".preparing").exists():
        raise ValueError("Data preparation is in progress. Retry when it completes.")
    path = directory / "manifest.json"
    if not path.exists():
        return None
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if not manifest.get("dataset_version"):
        raise ValueError("manifest.json has no dataset_version. Run prepare_data.py again.")
    return manifest


@lru_cache(maxsize=8)
def _read_parquet(path, dataset_version):
    """The content/config version is part of the cache key, with no TTL."""
    return pd.read_parquet(path)


def load_observations(path, dataset_version):
    """Load a copy of the observations for the given dataset version."""
    return _read_parquet(str(Path(path).resolve()), dataset_version).copy()


def load_source_links(path, dataset_version):
    """Load a copy of the links between observations and source files."""
    return _read_parquet(str(Path(path).resolve()), dataset_version).copy()


def select_area_observations(observations, source_links, area_config):
    """Select observations linked to the area's configured sources."""
    ids = source_links.loc[source_links["source_id"].isin(area_config["source_ids"]), "observation_id"]
    return observations.loc[observations["observation_id"].isin(ids)].copy()


def route_coordinates(geojson):
    """Validate WGS84 line geometries and return positions for fitting the view."""
    if not isinstance(geojson, dict):
        raise ValueError("Trail GeoJSON geometries must be JSON objects.")
    kind = geojson.get("type")
    if kind == "FeatureCollection":
        if not isinstance(geojson.get("features"), list):
            raise ValueError("Trail FeatureCollection needs a features list.")
        points = [point for feature in geojson.get("features", []) for point in route_coordinates(feature)]
    elif kind == "Feature":
        points = route_coordinates(geojson.get("geometry") or {})
    elif kind in ("LineString", "MultiLineString"):
        lines = [geojson.get("coordinates", [])] if kind == "LineString" else geojson.get("coordinates", [])
        if not isinstance(lines, list):
            raise ValueError("Trail coordinates must be arrays of positions.")
        points = []
        for line in lines:
            if not isinstance(line, list) or len(line) < 2:
                raise ValueError("Trail lines need at least two positions.")
            for point in line:
                if not isinstance(point, list) or len(point) < 2 or any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in point[:2]):
                    raise ValueError("Trail positions must be numeric [longitude, latitude].")
                if not (-180 <= point[0] <= 180 and -90 <= point[1] <= 90):
                    raise ValueError("Trail positions must use WGS84 longitude/latitude.")
                points.append(point[:2])
    else:
        raise ValueError("Trail GeoJSON must contain LineString or MultiLineString geometries.")
    if not points:
        raise ValueError("Trail GeoJSON has no line positions.")
    return points


def load_trail_geojson(area_config, config_path):
    """Load and validate the optional route relative to the config file."""
    relative = area_config.get("trail_geojson")
    if not relative:
        return None
    path = Path(config_path).resolve().parent / relative
    if not path.is_file():
        raise FileNotFoundError(f"Route file not found: {path}")
    geojson = json.loads(path.read_text(encoding="utf-8"))
    route_coordinates(geojson)
    return geojson
