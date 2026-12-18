import json

import pandas as pd
import pytest

from ecomap.data import load_manifest, load_observations, load_source_links, select_area_observations
from ecomap.preprocessing import clean_observations, prepare_dataset, read_csv


def test_invalid_coordinates_preserved_and_accuracy_not_zero(clean):
    by_id = clean.set_index("observation_id")
    assert by_id.loc["8", "coordinate_issue"] == "invalid_coordinate"
    assert by_id.loc["9", "coordinate_issue"] == "out_of_global_range"
    assert not by_id.loc[["8", "9"], "is_mappable"].any()
    assert by_id.loc["8", "latitude"] == "not a number"
    assert pd.isna(by_id.loc["1", "accuracy_m"])
    assert by_id.loc["1", "taxon_key"] == "123"


def test_names_optional_fields_and_accuracy_fallback():
    frame = pd.DataFrame([
        {"id": "999999999999999999", "latitude": "47", "longitude": "-122", "observed_on": "2024-01-01", "iconic_taxon_name": "NewClade", "scientific_name": "Synthetic name", "positional_accuracy": "12", "public_positional_accuracy": "24"},
        {"id": "2", "latitude": "", "longitude": "-122", "observed_on": "invalid", "iconic_taxon_name": "unknown", "species_guess": "Synthetic guess", "positional_accuracy": "9"},
    ]).fillna("").astype("string")
    clean = clean_observations(frame)
    assert clean.observation_id.tolist() == ["999999999999999999", "2"]
    assert clean.display_name.tolist() == ["Synthetic name", "Synthetic guess"]
    assert clean.accuracy_m.tolist() == [24, 9]
    assert clean.category.tolist() == ["NewClade", "Unknown"]
    assert clean.loc[1, "coordinate_issue"] == "missing_coordinate"


def test_duplicates_sources_conflicts_and_determinism(tmp_path, config, rows, write_csv):
    first = rows[0]
    later = {**first, "common_name": "New snapshot"}
    write_csv(tmp_path / "first.csv", [first, first])
    write_csv(tmp_path / "second.csv", [later])
    config["sources"].append({"source_id": "second", "file": "second.csv", "exported_at": "2025-01-01T00:00:00Z"})
    config["areas"][0]["source_ids"].append("second")
    output = tmp_path / "out"
    report = prepare_dataset(tmp_path, config, output)
    version = load_manifest(output)["dataset_version"]
    observations = load_observations(output / "observations.parquet", version)
    links = load_source_links(output / "observation_sources.parquet", version)
    assert len(observations) == 1 and len(links) == 2
    assert observations.iloc[0].display_name == "New snapshot"
    assert len(select_area_observations(observations, links, config["areas"][0])) == 1
    assert report["duplicate_rows"] == 2 and report["conflicting_ids"] == 1
    config["sources"].reverse()
    prepare_dataset(tmp_path, config, output)
    pd.testing.assert_frame_equal(observations, pd.read_parquet(output / "observations.parquet"))
    for source in config["sources"]:
        source["exported_at"] = None
    prepare_dataset(tmp_path, config, output)
    assert pd.read_parquet(output / "observations.parquet").iloc[0].selected_source_id == "first"


def test_input_version_changes_and_cached_data_reloads(prepared, write_csv, rows):
    raw, config_path, output, _ = prepared
    first = load_manifest(output)["dataset_version"]
    assert len(load_observations(output / "observations.parquet", first)) == len(rows)
    prepare_dataset(raw, config_path, output)
    assert load_manifest(output)["dataset_version"] == first
    write_csv(raw / "first.csv", rows[:2])
    prepare_dataset(raw, config_path, output)
    second = load_manifest(output)["dataset_version"]
    assert first != second
    assert len(load_observations(output / "observations.parquet", second)) == 2


def test_missing_sources_produce_explicit_empty_snapshot(tmp_path, config):
    output = tmp_path / "output"
    report = prepare_dataset(tmp_path, config, output)
    assert report["read_rows"] == 0
    assert report["missing_sources"][0]["source_id"] == "first"
    assert pd.read_parquet(output / "observations.parquet").empty


def test_utf8_bom_quoted_newline_and_bad_csv(tmp_path, write_csv, rows):
    path = write_csv(tmp_path / "bom.csv", [{**rows[0], "description": 'Synthetic, "quoted"\nsecond line'}], encoding="utf-8-sig")
    frame, info = read_csv(path)
    assert info["encoding"] == "utf-8-bom"
    assert frame.iloc[0].description == 'Synthetic, "quoted"\nsecond line'
    path.write_text('id,latitude,longitude,observed_on,iconic_taxon_name\n1,47,-122,2024-01-01,Plantae,EXTRA\n')
    with pytest.raises(ValueError, match="expected 5 fields"):
        read_csv(path)
    path.write_text("Exported at 2026-11-28\n")
    with pytest.raises(ValueError, match="Missing required columns"):
        read_csv(path)


def test_quality_report_and_raw_file_unchanged(prepared):
    raw, config_path, output, report = prepared
    before = (raw / "first.csv").read_bytes()
    prepare_dataset(raw, config_path, output)
    assert before == (raw / "first.csv").read_bytes()
    assert report["unique_observations"] == 9
    assert report["valid_dates"] == 7
    assert report["valid_coordinates"] == 7
    assert report["privacy_exclusions"] == 2
    assert report["final_precise_mappable_rows"] == 5
    assert json.loads((output / "quality_report.json").read_text()) == report


def test_outside_declared_area_is_reported_not_moved(tmp_path, rows, config, write_csv):
    write_csv(tmp_path / "first.csv", [{**rows[0], "latitude": "48"}])
    report = prepare_dataset(tmp_path, config, tmp_path / "output")
    assert report["sources"][0]["outside_observation_ids"] == ["1"]
    assert report["final_precise_mappable_rows"] == 1


def test_bad_input_leaves_last_successful_snapshot_intact(prepared):
    raw, config_path, output, _ = prepared
    before = (output / "observations.parquet").read_bytes()
    version = load_manifest(output)["dataset_version"]
    (raw / "first.csv").write_text("not,an,observation\n1,2,3\n")
    with pytest.raises(ValueError, match="Missing required columns"):
        prepare_dataset(raw, config_path, output)
    assert (output / "observations.parquet").read_bytes() == before
    assert load_manifest(output)["dataset_version"] == version


def test_unknown_time_conflict_is_independent_of_row_order(tmp_path, rows, config, write_csv):
    config["sources"][0]["exported_at"] = None
    conflicting = [rows[0], {**rows[0], "common_name": "Another synthetic name"}]
    path = tmp_path / "first.csv"
    output = tmp_path / "output"
    write_csv(path, conflicting)
    prepare_dataset(tmp_path, config, output)
    expected = pd.read_parquet(output / "observations.parquet")
    write_csv(path, list(reversed(conflicting)))
    prepare_dataset(tmp_path, config, output)
    pd.testing.assert_frame_equal(expected, pd.read_parquet(output / "observations.parquet"))


def test_public_loader_does_not_share_mutable_cached_frames(prepared):
    _, _, output, _ = prepared
    version = load_manifest(output)["dataset_version"]
    first = load_observations(output / "observations.parquet", version)
    first.loc[0, "display_name"] = "Changed by caller"
    second = load_observations(output / "observations.parquet", version)
    assert second.loc[0, "display_name"] != "Changed by caller"
