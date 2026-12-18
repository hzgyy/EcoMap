"""Stable PyDeck layers and an area/route-based initial camera."""

import math
import os

import pandas as pd
import pydeck as pdk

from .data import route_coordinates
from .taxonomy import category_color, category_label

OSM_STYLE = "app/static/osm-style.json"
MAP_HEIGHT = 540
MAP_WIDTH = 700
MAP_PADDING = 32


def area_polygon(area_config):
    """Return a closed longitude/latitude ring for the study bounds."""
    west, south, east, north = area_config["bounds"]
    return [[west, south], [east, south], [east, north], [west, north], [west, south]]


def initial_view(area_config, trail_geojson=None, *, width=MAP_WIDTH, height=MAP_HEIGHT):
    # Never fit to the filtered observation subset, including when it is empty.
    """Fit the study bounds and optional route into the padded map viewport."""
    points = area_polygon(area_config)
    if trail_geojson:
        points += route_coordinates(trail_geojson)
    west, east = min(point[0] for point in points), max(point[0] for point in points)
    south, north = min(point[1] for point in points), max(point[1] for point in points)
    # Fit in Web Mercator screen space, including latitude distortion. Deck.gl
    # uses a 512-pixel world at zoom 0; keep padding on all four sides.
    def mercator_y(latitude):
        """Convert latitude to normalized Web Mercator height."""
        latitude = max(-85.051129, min(85.051129, latitude))
        return math.asinh(math.tan(math.radians(latitude))) / (2 * math.pi)

    south_y, north_y = mercator_y(south), mercator_y(north)
    span_x, span_y = (east - west) / 360, north_y - south_y
    zoom_x = math.log2(max(1, width - 2 * MAP_PADDING) / (512 * span_x))
    zoom_y = math.log2(max(1, height - 2 * MAP_PADDING) / (512 * span_y))
    latitude = math.degrees(math.atan(math.sinh(math.pi * (south_y + north_y))))
    return pdk.ViewState(
        longitude=(west + east) / 2, latitude=latitude,
        zoom=max(0, min(zoom_x, zoom_y, 19)), pitch=0, bearing=0,
    )


def build_map(df, *, area_config, trail_geojson=None, basemap=True,
              width=MAP_WIDTH, height=MAP_HEIGHT, highlighted_category=None):
    # A second guard keeps private/invalid coordinates out of the browser payload.
    """Build a PyDeck map from public, valid observations and an optional route."""
    visible = df.loc[df["is_mappable"] & ~df["is_sensitive"]]
    data = []
    for row in visible.to_dict("records"):
        data.append({
            "position": [float(row["longitude_num"]), float(row["latitude_num"])],
            "color": (
                [155, 160, 165, 85]
                if highlighted_category is not None and row["category"] != highlighted_category
                else category_color(row["category"]) + [230 if highlighted_category else 190]
            ),
            "category_id": row["category"],
            "observation_id": str(row["observation_id"]),
            "name": row["display_name"],
            "scientific_name": row["scientific_name"] or "Not recorded",
            "date": row["observed_date"].strftime("%Y-%m-%d") if pd.notna(row["observed_date"]) else "Unknown date",
            "category": category_label(row["category"]),
            "quality": row["quality"],
        })
    if highlighted_category is not None:
        # Draw the highlighted points last so they remain visible in dense clusters.
        data.sort(key=lambda point: point["category_id"] == highlighted_category)
    layers = []
    if trail_geojson:
        layers.append(pdk.Layer(
            "GeoJsonLayer", id="trail-route", data=trail_geojson,
            stroked=True, filled=False, get_line_color=[225, 86, 35],
            get_line_width=4, line_width_units=pdk.types.String("pixels"),
            line_width_max_pixels=4,
        ))
    layers.append(pdk.Layer(
        "ScatterplotLayer", id="observations", data=data, pickable=True,
        get_position="position", get_fill_color="color", get_radius=18,
        radius_min_pixels=4, radius_max_pixels=10, stroked=True,
        get_line_color=[255, 255, 255, 200], line_width_min_pixels=0.5,
    ))
    return pdk.Deck(
        layers=layers, initial_view_state=initial_view(area_config, trail_geojson, width=width, height=height),
        # Serve a style URL: PyDeck restricts inline dicts to its Mapbox backend.
        # Streamlit's token-free renderer loads this OSM style without CARTO tiles.
        map_provider="carto" if basemap else None,
        map_style=os.environ.get("ECOMAP_MAP_STYLE", OSM_STYLE) if basemap else None,
        tooltip={"text": "{name}\nScientific name: {scientific_name}\nObserved: {date}\nCategory: {category}\nQuality: {quality}"},
    )
