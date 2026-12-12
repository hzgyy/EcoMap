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

from ecomap.data import (
    load_observations,
    select_area_observations,
    route_coordinates,
    load_trail_geojson,
)

#Smoke test on load_observations function
def test_smoke_load_observations():
    """
    author: jessiw31-ctrl
    reviewer: hzgyy
    category: smoke test
    """
    
#One-shot test for select_area_observations function
def test_one_shot_select_area_observations():
    """ 
    author: jessiw31-ctrl
    reviewer: hzgyy
    category: one-shot test
    """
#Edge test on route_coordinates function
def test_edge_route_coordinates():
    """ 
    author: jessiw31-ctrl
    reviewer: hzgyy
    category: edge test
    """  

#Pattern test on load_trail_geojson function
def test_pattern_load_trail_geojson():
    """ 
    author: jessiw31-ctrl
    reviewer: hzgyy
    category: pattern test
    """