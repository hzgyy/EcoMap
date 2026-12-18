"""Checks for the Twin Falls observation export and data cleaning."""

from pathlib import Path

import pandas as pd
import pytest

from ecomap.preprocessing import clean_observations

DATA = Path(__file__).resolve().parents[2] / "src/ecomap/data/raw/Twin_Falls_data.csv"


@pytest.fixture(scope="module")
def observations():
    return pd.read_csv(DATA)


def test_smoke_twin_falls_export(observations):
    """The tracked export loads and can be cleaned for mapping."""
    assert not observations.empty
    raw = pd.read_csv(DATA, dtype="string", keep_default_na=False)
    cleaned = clean_observations(raw)
    assert len(cleaned) == len(observations)
    assert cleaned["is_mappable"].any()


def test_species_record(observations):
    """author: keikoyuniki0511 | reviewer: WenjunD5 | category: one-shot test"""
    record = observations.loc[observations["id"] == 318289642]
    assert len(record) == 1
    assert record.iloc[0]["scientific_name"] == "Prophysaon foliolatum"


def test_missing_data_and_invalid_coordinates():
    """Missing names fall back safely and invalid coordinates cannot be mapped."""
    raw = pd.DataFrame([
        {"id": "1", "common_name": "", "scientific_name": "Test species",
         "latitude": "90", "longitude": "180", "observed_on": "", "iconic_taxon_name": ""},
        {"id": "2", "common_name": "", "scientific_name": "",
         "latitude": "", "longitude": "-122", "observed_on": "", "iconic_taxon_name": ""},
        {"id": "3", "common_name": "", "scientific_name": "",
         "latitude": "91", "longitude": "0", "observed_on": "", "iconic_taxon_name": ""},
        {"id": "4", "common_name": "", "scientific_name": "",
         "latitude": "47", "longitude": "invalid", "observed_on": "", "iconic_taxon_name": ""},
    ], dtype="string")
    cleaned = clean_observations(raw)
    assert cleaned["display_name"].tolist() == ["Test species", "Unknown taxon", "Unknown taxon", "Unknown taxon"]
    assert cleaned["is_mappable"].tolist() == [True, False, False, False]
    assert cleaned["coordinate_issue"].tolist() == [
        "", "missing_coordinate", "out_of_global_range", "invalid_coordinate"
    ]


def test_url_pattern(observations):
    """author: keikoyuniki0511 | reviewer: hzgyy | category: pattern test"""
    expected = "https://www.inaturalist.org/observations/" + observations["id"].astype(str)
    assert observations["url"].eq(expected).all()
