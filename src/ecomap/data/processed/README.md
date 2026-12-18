# Processed data

Run `python scripts/prepare_data.py` from the repository root to generate:

- `observations.parquet`: a snapshot with unique observation_id values, retaining original fields and derived columns.
- `observation_sources.parquet`: many-to-many observation_id/source_id associations.
- `quality_report.json`: ingestion, conflict, missing-value, exclusion, and source-boundary checks.
- `manifest.json`: input fingerprints, complete configuration, parameters, processing time, and dataset version.

Generated files are excluded from Git. Do not edit Parquet files manually; rerun preprocessing after updating data sources or configuration.
The app invalidates its cache using the manifest's content version and loads the new dataset on the next control interaction or browser refresh.
