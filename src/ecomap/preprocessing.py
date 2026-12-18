"""Strict CSV ingestion and deterministic, auditable Parquet snapshots."""

import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from .config import export_timestamp, load_config, validate_config
from .taxonomy import category_key

SCHEMA_VERSION = 1
REQUIRED_COLUMNS = {"id", "latitude", "longitude", "observed_on", "iconic_taxon_name"}
OPTIONAL_COLUMNS = {
    "time_observed_at", "quality_grade", "url", "image_url", "description",
    "place_guess", "positional_accuracy", "public_positional_accuracy",
    "geoprivacy", "taxon_geoprivacy", "species_guess", "scientific_name",
    "common_name", "taxon_id",
}
DERIVED_COLUMNS = {
    "observation_id", "display_name", "taxon_key", "category", "quality",
    "observed_date", "year", "month", "latitude_num", "longitude_num",
    "coordinate_issue", "is_mappable", "is_obscured", "is_private",
    "is_sensitive", "geoprivacy_normalized", "taxon_geoprivacy_normalized",
    "public_accuracy_m", "positional_accuracy_m", "accuracy_m", "record_url",
    "selected_source_id", "source_id", "_row_hash", "_export_time",
}
CONFLICT_RULE = (
    "Newest known exported_at wins; known beats unknown. Ties/unknown times: "
    "lexicographically smallest source_id, then SHA-256 of the raw row. "
    "File traversal and row order do not affect the selected snapshot."
)


def _digest(value):
    """Hash a JSON value using a stable serialization."""
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def read_csv(path):
    """Read UTF-8/BOM with standard quoting; reject ragged or malformed rows."""
    try:
        content = Path(path).read_bytes()
        reader = csv.reader(io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
        header = next(reader, [])
        missing = REQUIRED_COLUMNS - set(header)
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}. Use an observation CSV, not export metadata.")
        if len(set(header)) != len(header) or any(not col for col in header):
            raise ValueError("CSV header contains duplicate or empty column names.")
        if set(header) & DERIVED_COLUMNS:
            raise ValueError("CSV contains reserved derived columns; use the original iNaturalist export.")
        rows = []
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"Line {reader.line_num}: expected {len(header)} fields, received {len(row)}.")
            rows.append(row)
        df = pd.DataFrame(rows, columns=header, dtype="string")
        if df["id"].str.strip().eq("").any():
            raise ValueError("Blank observation id; correct the export before importing.")
        return df, {
            "sha256": hashlib.sha256(content).hexdigest(),
            "bytes": len(content), "rows": len(df),
            "encoding": "utf-8-bom" if content.startswith(b"\xef\xbb\xbf") else "utf-8",
        }
    except (UnicodeDecodeError, csv.Error, ValueError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def clean_observations(raw):
    """Preserve original columns verbatim; use separate derived columns."""
    df = raw.copy()
    for col in REQUIRED_COLUMNS | OPTIONAL_COLUMNS:
        if col not in df:
            df[col] = pd.Series("", index=df.index, dtype="string")
    df["observation_id"] = df["id"].str.strip()
    df["taxon_key"] = df["taxon_id"].str.strip().replace("", pd.NA)
    names = df[["common_name", "scientific_name", "species_guess"]].apply(lambda col: col.str.strip().replace("", pd.NA))
    df["display_name"] = names.bfill(axis=1).iloc[:, 0].fillna("Unknown taxon")
    df["category"] = df["iconic_taxon_name"].map(category_key).astype("string")
    df["quality"] = df["quality_grade"].str.strip().str.lower().replace("", "unknown")

    # observed_on is the local calendar date, never a UTC-converted timestamp.
    dates = df["observed_on"].str.strip()
    dates = dates.where(dates.str.fullmatch(r"\d{4}-\d{2}-\d{2}"))
    df["observed_date"] = pd.to_datetime(dates, format="%Y-%m-%d", errors="coerce")
    df["year"] = df["observed_date"].dt.year.astype("Int64")
    df["month"] = df["observed_date"].dt.month.astype("Int64")

    lat = pd.to_numeric(df["latitude"], errors="coerce").astype("Float64")
    lon = pd.to_numeric(df["longitude"], errors="coerce").astype("Float64")
    missing = df["latitude"].str.strip().eq("") | df["longitude"].str.strip().eq("")
    invalid = lat.isna() | lon.isna()
    in_range = (lat.between(-90, 90) & lon.between(-180, 180)).fillna(False)
    df["latitude_num"], df["longitude_num"] = lat, lon
    df["coordinate_issue"] = pd.Series("", index=df.index, dtype="string")
    df.loc[~in_range, "coordinate_issue"] = "out_of_global_range"
    df.loc[invalid, "coordinate_issue"] = "invalid_coordinate"
    df.loc[missing, "coordinate_issue"] = "missing_coordinate"
    df["is_mappable"] = in_range

    privacy = df[["geoprivacy", "taxon_geoprivacy"]].apply(lambda col: col.str.strip().str.lower())
    for col in privacy:
        df[f"{col}_normalized"] = privacy[col]
    df["is_obscured"] = privacy.eq("obscured").any(axis=1)
    df["is_private"] = privacy.eq("private").any(axis=1)
    df["is_sensitive"] = df["is_obscured"] | df["is_private"]
    for original, derived in (("public_positional_accuracy", "public_accuracy_m"), ("positional_accuracy", "positional_accuracy_m")):
        values = pd.to_numeric(df[original], errors="coerce").astype("Float64")
        df[derived] = values.where(values.ge(0) & values.lt(float("inf")))
    df["accuracy_m"] = df["public_accuracy_m"].fillna(df["positional_accuracy_m"])

    # The UI exposes only verified iNaturalist observation links, never arbitrary CSV URLs.
    urls = df["url"].str.strip()
    safe = urls.str.fullmatch(r"https://(?:www\.)?inaturalist\.org/observations/\d+/?")
    fallback = ("https://www.inaturalist.org/observations/" + df["observation_id"]).where(df["observation_id"].str.fullmatch(r"\d+"), "")
    df["record_url"] = urls.where(safe, fallback)
    return df


def outside_bounds(df, bounds):
    """Identify mappable observations outside the supplied study bounds."""
    west, south, east, north = bounds
    inside = df["longitude_num"].between(west, east) & df["latitude_num"].between(south, north)
    return df["is_mappable"] & ~inside.fillna(False)


def _counts(series):
    """Convert value counts to JSON-friendly keys and integers."""
    return {str(key): int(value) for key, value in series.value_counts().items()}


def prepare_dataset(raw_dir, sources_config, output_dir):
    """Merge configured files without changing them; return a quality report."""
    config = load_config(sources_config) if isinstance(sources_config, (str, Path)) else validate_config(sources_config)
    raw_dir, output_dir = Path(raw_dir), Path(output_dir)
    frames, fingerprints, source_reports, missing_sources = [], [], [], []
    for source in sorted(config["sources"], key=lambda item: item["source_id"]):
        path = raw_dir / source["file"]
        if not path.is_file():
            missing_sources.append({"source_id": source["source_id"], "file": source["file"]})
            continue
        frame, fingerprint = read_csv(path)
        fingerprint.update(source_id=source["source_id"], file=source["file"])
        fingerprints.append(fingerprint)
        cleaned = clean_observations(frame)
        outside = outside_bounds(cleaned, source["bounds"]) if source.get("bounds") else pd.Series(False, index=frame.index)
        source_reports.append({
            **fingerprint,
            "outside_declared_bounds": int(outside.sum()),
            "outside_observation_ids": sorted(set(cleaned.loc[outside, "observation_id"])),
        })
        frame["source_id"] = source["source_id"]
        frame["_export_time"] = export_timestamp(source.get("exported_at"))
        frames.append(frame)

    raw = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=sorted(REQUIRED_COLUMNS) + ["source_id", "_export_time"])
    raw_columns = sorted(set(raw.columns) - {"source_id", "_export_time"})
    raw[raw_columns] = raw[raw_columns].fillna("").astype("string")
    raw["observation_id"] = raw["id"].str.strip()
    raw["_row_hash"] = pd.Series([_digest(row) for row in raw[raw_columns].to_dict("records")], index=raw.index, dtype="string")
    links = raw[["observation_id", "source_id"]].drop_duplicates().sort_values(["observation_id", "source_id"]).reset_index(drop=True)
    conflicts = raw.groupby("observation_id")["_row_hash"].nunique()
    conflict_ids = sorted(conflicts[conflicts > 1].index.tolist())
    selected = raw.sort_values(["observation_id", "_export_time", "source_id", "_row_hash"], ascending=[True, False, True, True]).drop_duplicates("observation_id")
    winners = dict(zip(selected["observation_id"], selected["source_id"]))
    observations = clean_observations(selected.drop(columns=["_row_hash", "_export_time", "observation_id"]).rename(columns={"source_id": "selected_source_id"})).reset_index(drop=True)

    configured = {source["file"] for source in config["sources"]}
    unconfigured = sorted(str(path.relative_to(raw_dir)) for path in raw_dir.rglob("*") if path.is_file() and path.suffix.lower() == ".csv" and str(path.relative_to(raw_dir)) not in configured)
    report = {
        "read_rows": len(raw), "unique_observations": len(observations),
        "duplicate_rows": len(raw) - len(observations), "source_links": len(links),
        "conflicting_ids": len(conflict_ids), "conflict_rule": CONFLICT_RULE,
        "conflict_winners": {key: winners[key] for key in conflict_ids},
        "valid_dates": int(observations["observed_date"].notna().sum()),
        "unknown_dates": int(observations["observed_date"].isna().sum()),
        "valid_coordinates": int(observations["is_mappable"].sum()),
        "coordinate_exclusions": _counts(observations.loc[~observations["is_mappable"], "coordinate_issue"]),
        "privacy_exclusions": int(observations["is_sensitive"].sum()),
        "unknown_accuracy": int(observations["accuracy_m"].isna().sum()),
        "final_precise_mappable_rows": int((observations["is_mappable"] & ~observations["is_sensitive"]).sum()),
        "exclusion_note": "Coordinate and privacy counts may overlap; final count applies their union. Quality/date/category filters are not applied here. Outside-area coordinates are reported, not moved or removed.",
        "quality_counts": _counts(observations["quality"]),
        "category_counts": _counts(observations["category"]),
        "sources": source_reports, "missing_sources": missing_sources,
        "unconfigured_csv_files": unconfigured,
    }
    # Content/config hash invalidates caches without time-based TTL or raw reads in the UI.
    parameters = {"schema_version": SCHEMA_VERSION, "conflict_rule": CONFLICT_RULE}
    manifest = {
        "dataset_version": _digest({"inputs": fingerprints, "config": config, "parameters": parameters}),
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "parameters": parameters, "inputs": fingerprints, "config": config,
        "missing_sources": missing_sources,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    # Stage every artifact first. The UI refuses reads while publication is in progress.
    lock = output_dir / ".preparing"
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError(f"{lock} exists. Wait for preparation; if a previous process crashed, remove this empty marker and retry.") from exc
    try:
        with TemporaryDirectory(dir=output_dir, prefix=".staging-") as staging:
            stage = Path(staging)
            observations.to_parquet(stage / "observations.parquet", index=False)
            links.to_parquet(stage / "observation_sources.parquet", index=False)
            for name, data in (("quality_report.json", report), ("manifest.json", manifest)):
                (stage / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            for name in ("observations.parquet", "observation_sources.parquet", "quality_report.json", "manifest.json"):
                (stage / name).replace(output_dir / name)
    finally:
        lock.rmdir()
    return report
