"""
This file tests the functions in the data.py and filters.py file, which are used to build the 
data access layer and update filtered data for the website. 
The data.py and filters.py files are located under src/ecomap/. 
The dataset used for testing is in Rattlesnake_Ledge_data.csv,
located under data/raw/.
"""

import json
import pandas as pd
import pytest
import ecomap.data
import time
from ecomap.filters import filter_observations

import pandas as pd
import pytest
import ecomap.data
from ecomap.filters import filter_observations


# Smoke test on load_observations function
def test_smoke_load_observations(tmp_path):
    """
    Check whether the function successfully loads data from a data file.
    author: jessiw31-ctrl
    reviewer: hzgyy
    category: smoke test
    """
    df = pd.DataFrame({
        "observation_id": [1, 2, 3]
    })

    path = tmp_path / "observations.parquet"
    df.to_parquet(path, index=False)

    rattlesnake_data = ecomap.data.load_observations(
        path, dataset_version="test_v1"
    )

    assert isinstance(rattlesnake_data, pd.DataFrame)
    assert not rattlesnake_data.empty


# One-shot test for select_area_observations function
def test_one_shot_select_area_observations():
    """
    Check whether the returned observations match the expected
    observations associated with the selected source IDs.
    author: jessiw31-ctrl
    reviewer: hzgyy
    category: one-shot test
    """
    observations = pd.DataFrame({
        "observation_id": [1, 2, 3, 4],
        "category": ["Birds", "Mammals", "Insects", "Plants"]
    })

    source_links = pd.DataFrame({
        "observation_id": [1, 2, 3, 4],
        "source_id": [
            "rattlesnake",
            "rattlesnake",
            "wallace_falls",
            "wallace_falls"
        ]
    })

    area_config = {
        "source_ids": ["rattlesnake"]
    }

    expected_data = observations.iloc[[0, 1]].copy()

    selected_data = ecomap.data.select_area_observations(
        observations, source_links, area_config
    )

    assert selected_data.equals(expected_data)
    assert not selected_data.empty


# Edge test on route_coordinates function
def test_edge_route_coordinates():
    """
    Test for out-of-range coordinates and the ValueError it raises.
    author: jessiw31-ctrl
    reviewer: hzgyy
    category: edge test
    """
    geojson = {
        "type": "LineString",
        "coordinates": [
            [-180, -90],
            [180.01, 90]
        ]
    }

    with pytest.raises(
        ValueError,
        match="Trail positions must use WGS84 longitude/latitude."
    ):
        ecomap.data.route_coordinates(geojson)


# Pattern test on filter_observations function
@pytest.mark.parametrize("month", range(1, 13))
def test_pattern_filter_observations(month):
    """
    Verify that the same filtering rule holds for every valid month.
    author: jessiw31-ctrl
    reviewer: hzgyy
    category: pattern test
    """
    df = pd.DataFrame({
        "category": ["Birds"] * 12,
        "quality": ["research"] * 12,
        "year": [2026] * 12,
        "month": list(range(1, 13)),
        "is_sensitive": [False] * 12
    })

    result = filter_observations(
        df,
        categories=["Birds"],
        month=month,
        quality_grades=["research"],
        precise_only=True
    )

    assert len(result) == 1
    assert result["month"].iloc[0] == month