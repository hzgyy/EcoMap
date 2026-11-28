"""Small synthetic fixtures; never used as Wallace Falls observations in the app."""

import csv
import json

import pandas as pd
import pytest

from ecomap.preprocessing import clean_observations, prepare_dataset


@pytest.fixture
def rows():
    def row(id, date, category="Plantae", **extra):
        return {"id": id, "observed_on": date, "latitude": "47.88", "longitude": "-121.66", "iconic_taxon_name": category, "quality_grade": "research", "taxon_id": "123", **extra}
    return [
        row("1", "2023-10-31", common_name="Synthetic plant", time_observed_at="2023-11-01T06:30:00Z"),
        row("2", "2024-10-02", "Fungi", taxon_id="456"),
        row("3", "2024-11-15", "Aves", quality_grade="needs_id"),
        row("4", "", "Plantae", taxon_id=""),
        row("5", "2024-10-05", "Fungi", geoprivacy=" ObScUrEd "),
        row("6", "2024-10-05", "Fungi", taxon_geoprivacy="PRIVATE"),
        row("7", "2024-10-05", "Insecta", quality_grade="casual"),
        row("8", "2024-10-05", "Plantae", latitude="not a number"),
        row("9", "2024-02-30", "", longitude="181"),
    ]


@pytest.fixture
def clean(rows):
    return clean_observations(pd.DataFrame(rows).fillna("").astype("string"))


@pytest.fixture
def write_csv():
    def write(path, rows, encoding="utf-8"):
        fields = sorted({key for row in rows for key in row})
        with path.open("w", encoding=encoding, newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        return path
    return write


@pytest.fixture
def config():
    return {
        "sources": [{"source_id": "first", "file": "first.csv", "exported_at": "2024-01-01T00:00:00Z", "bounds": [-121.7, 47.86, -121.6, 47.91]}],
        "areas": [{"area_id": "synthetic", "name": "Synthetic test area", "source_ids": ["first"], "bounds": [-121.7, 47.86, -121.6, 47.91]}],
    }


@pytest.fixture
def prepared(tmp_path, rows, write_csv, config):
    raw = tmp_path / "raw"
    raw.mkdir()
    write_csv(raw / "first.csv", rows)
    config_path = tmp_path / "trails.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    output = tmp_path / "processed"
    report = prepare_dataset(raw, config_path, output)
    return raw, config_path, output, report
