import json
import math

import pytest

from ecomap.data import route_coordinates
from ecomap.config import DEFAULT_CONFIG, load_config
from ecomap.map_view import MAP_PADDING, build_map, initial_view
from ecomap.taxonomy import category_color, category_label


def test_map_payload_positions_privacy_and_stable_camera(clean, config):
    area = config["areas"][0]
    full = json.loads(build_map(clean, area_config=area).to_json())
    empty = json.loads(build_map(clean.iloc[:0], area_config=area).to_json())
    assert full["initialViewState"] == empty["initialViewState"]
    assert full["initialViewState"]["longitude"] < -121
    points = full["layers"][-1]["data"]
    assert len(points) == 5
    assert points[0]["position"] == [-121.66, 47.88]
    assert "observations" == full["layers"][-1]["id"] == empty["layers"][-1]["id"]
    assert {row["date"] for row in points} >= {"Unknown date", "2023-10-31"}
    assert all(layer["@@type"] != "PolygonLayer" for layer in full["layers"])
    offline = json.loads(build_map(clean, area_config=area, basemap=False).to_json())
    assert offline.get("mapProvider") is None
    assert offline.get("mapStyle") is None


def test_category_colors_and_fungi_are_independent():
    assert category_color("Fungi") != category_color("Plantae")
    assert category_label("Animalia") == "Other animals"
    assert category_color("NewClade") == category_color("NewClade")
    assert category_label("NewClade") == "NewClade"


def test_optional_real_route_layer_and_validation(clean, config):
    route = {"type": "LineString", "coordinates": [[-121.66, 47.88], [-121.5, 47.94]]}
    deck = json.loads(build_map(clean, area_config=config["areas"][0], trail_geojson=route).to_json())
    assert "trail-route" in [layer["id"] for layer in deck["layers"]]
    route_layer = next(layer for layer in deck["layers"] if layer["id"] == "trail-route")
    assert route_layer["lineWidthUnits"] == "pixels"  # Literal, not an accessor expression.
    assert route_layer["lineWidthMaxPixels"] == 4
    assert deck["initialViewState"]["longitude"] == pytest.approx(-121.6)
    assert deck["initialViewState"]["latitude"] == pytest.approx(47.9)
    assert route_coordinates(route) == route["coordinates"]
    with pytest.raises(ValueError, match="WGS84"):
        route_coordinates({"type": "LineString", "coordinates": [[0, 0], [1000, 0]]})


@pytest.mark.parametrize("width,height", [(700, 540), (1200, 540), (360, 540)])
def test_wallace_falls_bounds_fit_with_padding(width, height):
    area = load_config(DEFAULT_CONFIG)["areas"][0]
    view = initial_view(area, width=width, height=height)
    west, south, east, north = area["bounds"]
    scale = 512 * 2 ** view.zoom

    def mercator_y(latitude):
        return math.log(math.tan(math.pi / 4 + math.radians(latitude) / 2)) / (2 * math.pi)

    projected = [
        (width / 2 + (longitude - view.longitude) / 360 * scale,
         height / 2 - (mercator_y(latitude) - mercator_y(view.latitude)) * scale)
        for longitude, latitude in [(west, south), (east, north)]
    ]
    for x, y in projected:
        assert MAP_PADDING - 0.001 <= x <= width - MAP_PADDING + 0.001
        assert MAP_PADDING - 0.001 <= y <= height - MAP_PADDING + 0.001
    # At least one dimension fills the padded viewport, avoiding excessive zoom-out.
    occupied_width = abs(projected[1][0] - projected[0][0])
    occupied_height = abs(projected[1][1] - projected[0][1])
    assert max(occupied_width / (width - 2 * MAP_PADDING), occupied_height / (height - 2 * MAP_PADDING)) == pytest.approx(1)


def test_highlight_category_keeps_selected_color_and_grays_others(clean, config):
    category = clean.loc[clean["is_mappable"] & ~clean["is_sensitive"], "category"].iloc[0]
    deck = json.loads(build_map(
        clean, area_config=config["areas"][0], highlighted_category=category
    ).to_json())
    points = deck["layers"][-1]["data"]
    selected = [point for point in points if point["category_id"] == category]
    others = [point for point in points if point["category_id"] != category]
    assert selected and others
    assert all(point["color"] == category_color(category) + [230] for point in selected)
    assert all(point["color"] == [155, 160, 165, 85] for point in others)
    assert points[-1]["category_id"] == category
