"""Small, validated source/area configuration; no database or UI dependencies."""

import json
import math
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = Path(__file__).resolve().parent / "data"
DEFAULT_CONFIG = DATA_ROOT / "trails/trails.json"
DEFAULT_RAW = DATA_ROOT / "raw"
DEFAULT_PROCESSED = DATA_ROOT / "processed"


def validate_bounds(bounds):
    """Check that bounds are ordered WGS84 coordinates."""
    if not isinstance(bounds, list) or len(bounds) != 4:
        raise ValueError("bounds must be [west, south, east, north].")
    if any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in bounds):
        raise ValueError("bounds must contain four finite numbers.")
    west, south, east, north = bounds
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("bounds must be ordered and within global coordinate ranges.")


def export_timestamp(value):
    """Unknown export times sort before known times; require timezone when known."""
    if not value:
        return float("-inf")
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError("missing timezone")
        return stamp.timestamp()
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError(f"Invalid exported_at {value!r}; use ISO 8601 with timezone or null.") from exc


def validate_config(config):
    """Validate source definitions and references from study areas."""
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object with sources and areas.")
    for group, key in (("sources", "source_id"), ("areas", "area_id")):
        entries = config.get(group)
        if not isinstance(entries, list) or (group == "areas" and not entries):
            raise ValueError(f"Configuration needs a {group} list (at least one area).")
        if any(not isinstance(entry, dict) for entry in entries):
            raise ValueError(f"Every {group} entry must be a JSON object.")
        ids = [entry.get(key) for entry in entries]
        if any(not isinstance(x, str) or not x.strip() for x in ids) or len(set(ids)) != len(ids):
            raise ValueError(f"Every {key} must be a unique nonempty string.")
    source_ids = {source["source_id"] for source in config["sources"]}
    for source in config["sources"]:
        if not isinstance(source.get("file"), str) or not source["file"] or Path(source["file"]).is_absolute() or ".." in Path(source["file"]).parts:
            raise ValueError("Source file must be a relative path beneath raw_dir.")
        export_timestamp(source.get("exported_at"))
        if source.get("bounds") is not None:
            validate_bounds(source["bounds"])
    for area in config["areas"]:
        validate_bounds(area.get("bounds"))
        if not isinstance(area.get("name"), str) or not area["name"].strip() or not isinstance(area.get("source_ids"), list):
            raise ValueError("Every area needs a name and source_ids list.")
        if any(not isinstance(value, str) for value in area["source_ids"]):
            raise ValueError("Area source_ids must contain strings.")
        if area.get("trail_geojson") is not None and not isinstance(area["trail_geojson"], str):
            raise ValueError("trail_geojson must be a file path or null.")
        if not set(area["source_ids"]).issubset(source_ids):
            raise ValueError(f"Area {area['area_id']} references an undefined source_id.")
    return config


def load_config(path=DEFAULT_CONFIG):
    """Read and validate the study area configuration from JSON."""
    with Path(path).open(encoding="utf-8") as handle:
        return validate_config(json.load(handle))
