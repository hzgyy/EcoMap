"""Smoke, one-shot, edge, and pattern checks for the implemented map visualizations."""
import json
from pathlib import Path

import pydeck as pdk
import pytest
from streamlit.testing.v1 import AppTest

from ecomap.map_view import build_map, initial_view


def test_smoke_map_can_be_built(clean, config):
    """
    Check that the map can be created with normal data.
    author: hzgyy
    reviewer: keikoyuniki0511-coder
    category: smoke test
    """
    # Create the map.
    area_config = config["areas"][0]
    deck = build_map(clean, area_config=area_config)

    # Check the map object and its basic settings.
    assert isinstance(deck, pdk.Deck), "The result should be a PyDeck map."
    map_data = json.loads(deck.to_json())
    assert len(map_data["layers"]) > 0, "The map should have at least one layer."
    assert "initialViewState" in map_data, "The map should have an initial view."


def test_one_shot_known_route_and_observation(clean, config):
    """Check the route and point coordinates for one known example.
    author: hzgyy
    reviewer: keikoyuniki0511-coder
    category: one-shot test
    """
    # Create a map with a short route and one observation.
    route = {
        "type": "LineString",
        "coordinates": [[-121.68, 47.87], [-121.65, 47.90]],
    }
    observation = clean.iloc[:1]
    area_config = config["areas"][0]
    deck = build_map(observation, area_config=area_config, trail_geojson=route)
    map_data = json.loads(deck.to_json())

    # Find the route and observation layers by name.
    route_layer = None
    observation_layer = None
    for layer in map_data["layers"]:
        if layer["id"] == "trail-route":
            route_layer = layer
        if layer["id"] == "observations":
            observation_layer = layer

    assert route_layer is not None, "The route layer should exist."
    assert observation_layer is not None, "The observation layer should exist."

    # Compare the map data with the expected results.
    assert route_layer["data"] == route, "The route should match the input coordinates."
    points = observation_layer["data"]
    assert len(points) == 1, "The map should contain exactly one observation."
    assert points[0]["position"] == [-121.66, 47.88], "The observation coordinates should match the input."


def test_edge_empty_selection_categories(monkeypatch, prepared):
    """Clearing all categories should show zero observations and keep the map
    author: hzgyy
    reviewer: keikoyuniki0511-coder
    category: edge test
    """
    # Use temporary test data instead of the real dataset.
    monkeypatch.setenv("ECOMAP_CONFIG", str(prepared[1]))
    monkeypatch.setenv("ECOMAP_DATA_DIR", str(prepared[2]))

    # Start the app.
    app_path = Path(__file__).resolve().parents[2] / "src/ecomap/app.py"
    app = AppTest.from_file(str(app_path), default_timeout=15)
    app.query_params["trail"] = "wallace-falls"
    app.run()
    assert len(app.exception) == 0, "The app should start without errors."

    # The first multiselect is Categories. Clear it and rerun the app.
    app.multiselect[0].set_value([])
    app.run()

    assert len(app.exception) == 0, "Clearing categories should not cause an error."
    assert app.metric[0].value == "0", "The observation count should be zero."
    assert len(app.get("deck_gl_json_chart")) == 1, "The map should still be present."


def test_pattern_map_zoom(config):
    """Doubling the longitude range should reduce zoom by one level.
    author: hzgyy
    reviewer: keikoyuniki0511-coder
    category: pattern test
    """
    area = config["areas"][0].copy()

    # Keep latitude,change the longitude range
    area["bounds"] = [-122.1, 47.88, -121.9, 47.89]
    small_view = initial_view(area, width=700, height=540)
    area["bounds"] = [-122.2, 47.88, -121.8, 47.89]
    medium_view = initial_view(area, width=700, height=540)
    area["bounds"] = [-122.4, 47.88, -121.6, 47.89]
    large_view = initial_view(area, width=700, height=540)

    assert medium_view.zoom == pytest.approx(small_view.zoom - 1), "Doubling the range should reduce zoom by one."
    assert large_view.zoom == pytest.approx(medium_view.zoom - 1), "Doubling the range again should reduce zoom by one more."
