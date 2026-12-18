"""EcoMap's local Streamlit application. Run: python -m streamlit run app.py."""

import calendar
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from ecomap.config import DEFAULT_CONFIG, DEFAULT_PROCESSED, load_config
from ecomap.data import (
    empty_observations, load_manifest, load_observations, load_source_links,
    load_trail_geojson, select_area_observations,
)
from ecomap.filters import filter_observations
from ecomap.map_view import MAP_HEIGHT, build_map
from ecomap.preprocessing import outside_bounds
from ecomap.styles import category_filter_css, category_legend_html
from ecomap.site import landing_page_html
from ecomap.taxonomy import category_color, category_label, ordered_categories


def render_app():
    """Render the landing page or the selected trail's interactive study area."""
    st.set_page_config(page_title="EcoMap · Historical observations", page_icon="🌿", layout="wide")
    selected_trail = st.query_params.get("trail")
    trail_areas = {
        "mount-si": "mount_si",
        "twin-falls": "twin_falls",
        "rattlesnake": "rattlesnake_ledge",
        "wallace-falls": "wallace_falls",
    }
    if not selected_trail or selected_trail not in trail_areas:
        st.markdown(
            """<style>
            [data-testid="stSidebar"], [data-testid="stHeader"],
            [data-testid="stToolbar"], #MainMenu, footer {display: none;}
            .block-container {max-width: none; padding: 0;}
            </style>""",
            unsafe_allow_html=True,
        )
        components.html(landing_page_html(), height=950, scrolling=True)
        st.stop()

    if st.button("← All trails"):
        st.query_params.clear()
        st.rerun()
    st.title("EcoMap")
    st.write("Explore historical wildlife observations around Seattle hiking study areas.")
    st.caption("Community reports from iNaturalist · Historical observations, not animal counts, population density, or encounter predictions.")

    config_path = Path(os.environ.get("ECOMAP_CONFIG", DEFAULT_CONFIG))
    data_dir = Path(os.environ.get("ECOMAP_DATA_DIR", DEFAULT_PROCESSED))
    try:
        config = load_config(config_path)
        manifest = load_manifest(data_dir)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        st.error(f"Cannot load configuration or data: {exc}")
        st.info("Check data/trails/trails.json, then run python scripts/prepare_data.py.")
        st.stop()

    areas = {area["area_id"]: area for area in config["areas"]}
    with st.sidebar:
        st.header("Explore observations")
        area_keys = list(areas)
        initial_area = trail_areas[selected_trail]
        area_id = st.selectbox(
            "Trail / Study area", area_keys,
            index=area_keys.index(initial_area) if initial_area in areas else 0,
            format_func=lambda key: areas[key]["name"],
            key=f"study-area:{selected_trail}",
        )
    area = areas[area_id]
    report = {}
    observations = empty_observations()
    if manifest:
        try:
            version = manifest["dataset_version"]
            observations = select_area_observations(
                load_observations(data_dir / "observations.parquet", version),
                load_source_links(data_dir / "observation_sources.parquet", version), area,
            )
            report = json.loads((data_dir / "quality_report.json").read_text(encoding="utf-8"))
            if load_manifest(data_dir)["dataset_version"] != version:
                st.rerun()
        except (OSError, ValueError, KeyError, TypeError) as exc:
            st.error(f"Cannot read prepared data: {exc}. Run python scripts/prepare_data.py again.")
            st.stop()
        if manifest.get("config") != config:
            st.warning("Configuration changed after data preparation. Run python scripts/prepare_data.py to update the snapshot.")
        if manifest.get("missing_sources"):
            st.warning("Some configured CSV files were missing at preparation. See Data snapshot below.")
    if observations.empty:
        st.info("No real data available for this study area. Place the original CSV in data/raw, configure its source, and run python scripts/prepare_data.py. No synthetic observations are displayed.")

    # Reset area-specific controls when the area or content version changes.
    control_key = f"{area_id}:{manifest['dataset_version'] if manifest else 'empty'}"
    categories_available = ordered_categories(observations["category"].unique())
    quality_available = sorted(observations["quality"].unique())
    st.html(f"<style>{category_filter_css(categories_available)}</style>")
    with st.sidebar:
        with st.container(key="category-filter"):
            categories = st.multiselect("Categories", categories_available, default=categories_available, format_func=category_label, key=f"categories:{control_key}")
        all_months = st.checkbox("All months", value=True, key=f"all-months:{control_key}")
        month = None
        if not all_months:
            month = st.slider("Month", 1, 12, 1, step=1, key=f"month:{control_key}")
            st.caption(calendar.month_name[month])
        years = observations["year"].dropna()
        year_range = None
        if not years.empty:
            low, high = int(years.min()), int(years.max())
            if low < high:
                year_range = st.slider("Year range", low, high, (low, high), step=1, key=f"years:{control_key}")
            else:
                year_range = (low, high)
                st.caption(f"Year: {low} (only recorded year)")
        else:
            st.caption("No valid observation dates available.")
        quality = st.multiselect("Quality", quality_available, default=[value for value in ("research", "needs_id") if value in quality_available], key=f"quality:{control_key}")
        st.checkbox("Precise public locations only", value=True, disabled=True)
        st.caption("Obscured and private locations are always excluded in this version. Public location accuracy may still be unknown or low.")
        st.caption("Unknown dates remain in All months, regardless of year range; choosing a month excludes them. Filters combine with AND.")

    matched = filter_observations(observations, categories=categories, month=month,
                                  year_range=year_range, quality_grades=quality, precise_only=False)
    visible = matched.loc[matched["is_mappable"] & ~matched["is_sensitive"]].copy()
    excluded = len(matched) - len(visible)
    dated = visible["observed_date"].dropna()
    date_range = f"{dated.min():%Y-%m-%d} – {dated.max():%Y-%m-%d}" if not dated.empty else "Unknown / no dates"
    columns = st.columns([1, 1, 2])
    columns[0].metric("Mapped observations", f"{len(visible):,}")
    columns[1].metric("Taxa", f"{visible['taxon_key'].nunique():,}")
    columns[2].metric("Observation dates", date_range)
    trail = None
    try:
        trail = load_trail_geojson(area, config_path)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        st.warning(f"Route unavailable: {exc}. Showing the study area instead.")
    outside = int(outside_bounds(visible, area["bounds"]).sum())
    if outside:
        st.warning(f"{outside} shown records fall outside the configured study area. Coordinates are retained as exported; the initial view stays on the study area.")

    # Render the map on the first run, independently of the help expander.
    offline = st.session_state.get("offline-basemap", False)
    highlight_key = f"highlight:{area_id}"
    record_key = f"highlight-record:{area_id}"
    generation_key = f"map-generation:{area_id}"
    chart_key = f"map:{area_id}:selection:{st.session_state.get(generation_key, 0)}"

    def select_category():
        """Remember the category and record selected on the map."""
        selection = st.session_state[chart_key]["selection"]
        points = selection.get("objects", {}).get("observations", [])
        # A chart update can emit an empty selection. Keep the last category
        # until the user explicitly clears it or chooses another point.
        if points:
            st.session_state[highlight_key] = points[0].get("category_id")
            st.session_state[record_key] = str(points[0].get("observation_id"))

    def clear_category():
        """Clear the highlight and reset the map selection state."""
        st.session_state[highlight_key] = None
        st.session_state[record_key] = None
        st.session_state[generation_key] = st.session_state.get(generation_key, 0) + 1

    highlighted = st.session_state.get(highlight_key)
    # Clear a selection if its category is no longer available after filtering.
    if highlighted and highlighted not in set(visible["category"]):
        highlighted = None
        st.session_state[highlight_key] = None
    selected_record = st.session_state.get(record_key)
    if selected_record and selected_record not in set(visible["observation_id"].astype(str)):
        selected_record = None
        st.session_state[record_key] = None
    st.caption("Click a map point to highlight its category and matching table row.")
    if highlighted:
        st.button(f"Clear highlight · {category_label(highlighted)}",
                  key=f"clear-highlight:{area_id}", on_click=clear_category)
    st.pydeck_chart(
        build_map(visible, area_config=area, trail_geojson=trail, basemap=not offline,
                  highlighted_category=highlighted),
        width="stretch", height=MAP_HEIGHT, key=chart_key,
        on_select=select_category, selection_mode="single-object",
    )
    st.caption("Map © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [Report a map issue](https://www.openstreetmap.org/fixthemap)")
    if visible.empty:
        st.info("No observations match the current filters. The map remains centered on the selected study area.")
    if trail:
        st.caption("Orange line: supplied trail geometry. Observations are still selected by export source, not distance to the trail.")
    else:
        st.caption("View fitted to the export study area. No trail geometry supplied; this area is not the full trail or a trail-distance buffer.")
    st.html(category_legend_html(categories_available, visible))

    st.caption(f"{visible['observed_date'].isna().sum():,} shown with unknown dates · {visible['taxon_key'].isna().sum():,} without taxon IDs (excluded from Taxa).")
    st.caption(f"Excluded from map and table after the category/time/quality filters: {excluded:,} unique records. Invalid/missing coordinates: {(~matched['is_mappable']).sum():,}; obscured/private locations: {matched['is_sensitive'].sum():,}. Reasons may overlap.")
    with st.expander("Map display & connection help"):
        st.checkbox("Hide online basemap (offline mode)", value=False, key="offline-basemap")
        st.write("The map loads automatically. If background tiles fail to load, use offline mode to keep the observation and optional trail layers. Filtering and the table work without network access. A WebGL-capable browser is required for the map.")

    st.subheader("Observation records")
    # Keep the selected record at the top so its highlight is immediately visible.
    table_source = visible.copy()
    table_source.index = table_source["observation_id"].astype(str)
    if selected_record:
        table_source = table_source.loc[
            [selected_record] + [index for index in table_source.index if index != selected_record]
        ]
        st.caption(f"Selected observation · {selected_record} · Shown at the top of the table")
    table = table_source[["record_url", "display_name", "scientific_name", "observed_date", "category", "quality", "accuracy_m", "public_accuracy_m", "positional_accuracy_m"]].copy()
    table["observed_date"] = table["observed_date"].dt.strftime("%Y-%m-%d").fillna("Unknown date")
    table["scientific_name"] = table["scientific_name"].replace("", "Not recorded")
    table["category"] = table["category"].map(category_label)
    if selected_record:
        table = table.style.set_properties(
            subset=pd.IndexSlice[[selected_record], :],
            **{"background-color": "#cdebd7", "color": "#153d26", "font-weight": "bold"},
        )
    st.dataframe(table, width="stretch", hide_index=True, column_config={
        "display_name": "Name", "scientific_name": "Scientific name",
        "observed_date": "Observed on", "category": "Category", "quality": "Quality",
        "accuracy_m": st.column_config.NumberColumn("Location uncertainty (m)", help="Public positional accuracy preferred, then positional accuracy. Blank means unknown, not zero.", format="%.0f"),
        "public_accuracy_m": st.column_config.NumberColumn("Public uncertainty (m)", format="%.0f"),
        "positional_accuracy_m": st.column_config.NumberColumn("Reported uncertainty (m)", format="%.0f"),
        "record_url": st.column_config.LinkColumn("Original record", display_text="View on iNaturalist"),
    })
    st.caption("Each row is a historical report. No records does not mean a taxon is absent. Taxa counts use taxon IDs, which may represent different taxonomic ranks. Photos are not loaded.")
    with st.expander("Data snapshot & provenance"):
        st.write(f"Study bounds [west, south, east, north]: {area['bounds']}")
        if manifest:
            st.write(f"Dataset version: {manifest['dataset_version'][:16]}")
            st.write(f"Processed at: {manifest['processed_at']}")
            for source in manifest["config"]["sources"]:
                if source["source_id"] in area["source_ids"]:
                    st.write(f"Source: {source['source_id']} · Exported at: {source.get('exported_at') or 'Unknown'}")
                    st.code(source.get("query") or "Query not recorded", language=None)
            st.json(report)
        else:
            st.write("No prepared dataset. Run python scripts/prepare_data.py.")


if __name__ == "__main__":
    render_app()
