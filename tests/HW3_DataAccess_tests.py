"""
This file tests the functions in the data.py file, which is used to build the 
data access layer for the website. 
The data.py file is located under src/ecomap/. 
The dataset used for testing is in Rattlesnake_Ledge_data.csv,
located under src/inatural_data/.
"""

import json
import pandas as pd
import pytest
import ecomap.data

#Smoke test on load_observations function
def test_smoke_load_observations():
    """
    check whether the function successfully loads the data from the data file
    author: jessiw31-ctrl
    reviewer: hzgyy
    category: smoke test
    """
    rattlesnake_data = ecomap.data.load_observations("../src/inatural_data/Rattlesnake_Ledge_data.csv")
    assert isinstance(rattlesnake_data, pd.DataFrame)
    assert not rattlesnake_data.empty

#One-shot test for select_area_observations function
def test_one_shot_select_area_observations():
    """ 
    check whether the returned selected data matches the expected data from the data file
    author: jessiw31-ctrl
    reviewer: hzgyy
    category: one-shot test
    """
    area_bounds = {
      "lat_min": 47.43,
      "lat_max": 47.435,
      "lon_min": -122.778,
      "lon_max": -122.77,}
    rattlesnake_data = ecomap.data.load_observations("../src/inatural_data/Rattlesnake_Ledge_data.csv")
    expected_data = rattlesnake_data[
      rattlesnake_data["latitude"].between(area_bounds["lat_min"], area_bounds["lat_max"])
      & rattlesnake_data["longitude"].between(area_bounds["lon_min"], area_bounds["lon_max"])]
    
    source_links = rattlesnake_data
    area_config = area_bounds
    selected_data = ecomap.data.select_area_observations(rattlesnake_data, source_links, area_config)
    assert selected_data.equals(expected_data)
    assert not selected_data.empty

#Edge test on route_coordinates function
def test_edge_route_coordinates():
    """ 
    test for out-of-range coordinates and the value error it raises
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

#Pattern test on load_trail_geojson function
def test_pattern_load_trail_geojson():
    """ 
    author: jessiw31-ctrl
    reviewer: hzgyy
    category: pattern test
    """
    