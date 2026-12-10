# EcoMap

A UW CSE583 course project for exploring **historical iNaturalist observations** near hiking study areas around Seattle.
The first version uses Python, Streamlit, PyDeck, pandas, and local Parquet files, with an English interface.
The app does not query iNaturalist or train models. Historical report counts do not represent animal counts, population density, or encounter probabilities.

## Installation and startup on Ubuntu

Run these commands from the repository root. Reuse the existing `cse583` environment when available; do not modify system Python:

```bash
conda activate cse583
python -m pip install -r requirements.txt
python scripts/prepare_data.py --raw-dir data/raw --config data/trails/trails.json --output-dir data/processed
python -m pytest
python -m streamlit run app.py
```

`requirements.txt` installs the project as an editable package, including test dependencies. Dependency ranges are defined in `pyproject.toml`; no manual `PYTHONPATH` configuration is required.
Without Conda, create a virtual environment using Python 3.10 or later, then run the same preparation, test, and startup commands:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The app listens on localhost by default. Open <http://127.0.0.1:8501> and press Ctrl+C in the terminal to stop it.
`.streamlit/config.toml` enables static serving for the local basemap style file, so start the app from the repository root.
To allow access from an existing trusted network, explicitly run:

```bash
python -m streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

No public deployment, firewall changes, or permanent system service is configured.

## Current real data and import

The real CSV provided in this workspace is located at:

```text
data/raw/wallace_falls_obs.csv/observations-823049.csv
```

`wallace_falls_obs.csv` is a directory; its `README.txt` contains export metadata only.
Original observation files remain unchanged. The importer reads only CSV files listed in the configuration and does not automatically include other files.
Raw and generated datasets are excluded by `.gitignore`, so other repository copies need their own CSV files.
When no CSV is available, preprocessing produces an empty dataset with a missing-source report. The app displays **No real data**, keeps the study-area map and import instructions, and never substitutes synthetic test fixtures for real observations.

The current source was exported at `2026-11-28T07:09:59Z` (November 27 at 23:09:59 in Seattle), using this query:

```text
quality_grade=any&identifications=any&captive=false&swlat=47.86770719829907&swlng=-121.68138595170267&nelat=47.9010258612193&nelng=-121.64512819192531
```

Actual statistics from this import:

| Measure | Value |
| --- | ---: |
| Input rows / unique observations / source links | 2,744 / 2,744 / 2,744 |
| Duplicate rows / conflicting IDs | 0 / 0 |
| Valid dates / unknown dates | 2,736 / 8 |
| Valid global coordinates / outside declared bounds | 2,744 / 0 |
| Obscured or private locations excluded | 16 |
| Unknown location accuracy | 744 |
| Mappable after privacy exclusions, all quality grades | 2,728 |
| Mappable with the default research + needs_id filter | 2,699 |
| Taxa / valid date range in the default result | 765 / 2006-04-28 to 2026-11-11 |

Quality distribution: research 1,412, needs_id 1,303, and casual 29. These figures describe the current real snapshot. After updating the data, consult `quality_report.json` and the app for current statistics.

## Filtering and display rules

- Areas select observations through `source_id` links. The same observation_id is counted once even when it appears in multiple sources.
- Categories use the original `iconic_taxon_name` values as keys. All categories available in the selected area are selected by default; clearing the selection gives zero results. Plants, fungi, birds, and other groups remain separate. New categories retain their original values and receive stable fallback colors.
- All months is enabled by default. Disable it to select an integer month from 1 to 12. October means historical observations from every October within the selected year range.
- The year range comes from valid `observed_on` dates in the selected area. A range slider is omitted when there is only one year or no valid dates.
- Unknown dates remain visible in All months regardless of the year range; selecting a specific month excludes them. Year and month are extracted directly from the local calendar date without conversion through UTC.
- Quality defaults to research and needs_id, intersected with the available grades. An area containing only casual observations has zero results until the user explicitly selects casual.
- This version always excludes locations whose `geoprivacy` or `taxon_geoprivacy` is obscured/private. The corresponding checkbox stays checked and disabled. Public coordinates can still have low or unknown accuracy and are not guaranteed to align with a trail.
- Missing, invalid, or globally out-of-range coordinates are excluded from the map, table, and statistics, with separate exclusion counts. Globally valid coordinates outside the source's declared study bounds are reported and retained without silently moving them.
- Map points, the table, and headline statistics share the same final mappable result. Taxa counts use nonempty taxon_id values; not every taxonomic unit is a species. Records without taxon IDs are reported separately.
- Display names prefer common_name, then scientific_name, then species_guess, and finally Unknown taxon. Tooltips show the name, scientific name, date, category, and quality. The table links to original observations.
- Accuracy is measured in meters, preferring public_positional_accuracy and falling back to positional_accuracy. Unknown accuracy stays blank rather than becoming zero. Both original fields and their numeric derived columns are retained.
- The app does not load image_url values or embed photos with unverified licenses. No records does not mean a taxon is absent.

## Adding CSV files, areas, and trails

Configuration is stored in `data/trails/trails.json`. The bounds order is `[west, south, east, north]`; map positions use `[longitude, latitude]`.

To add another export, put its CSV in `data/raw/`, add an entry to the `sources` array, and add its source_id to the appropriate area's source_ids:

```json
{
  "source_id": "wallace_falls_next",
  "file": "wallace_falls_next.csv",
  "exported_at": null,
  "query": "Enter the actual query parameters used for this export",
  "bounds": [-121.68138595170267, 47.86770719829907, -121.64512819192531, 47.9010258612193]
}
```

When known, set `exported_at` to an ISO 8601 timestamp with a timezone; do not guess it. Source bounds can be omitted if unknown, but area bounds are required.
Assign each export its own source_id. The importer does not assume future exports also use `captive=false`; it records their actual query parameters.

To add another study area, append an entry to `areas` with a unique area_id, display name, actual bounds, source_ids, and optional trail_geojson. Areas may share sources. This first version selects observations by source association rather than spatial distance.

If a real, complete trail becomes available, place its WGS84 GeoJSON in `data/trails/` and set the corresponding area field:

```json
"trail_geojson": "wallace_falls.geojson"
```

The path is relative to the configuration file's directory. Supported GeoJSON types are LineString, MultiLineString, Feature, and FeatureCollection. Missing or invalid files produce a message, while the map remains positioned on the study area.
The trail is an overlay and contributes to the initial view bounds; it **does not automatically replace source associations with trail-distance associations**. The export rectangle does not guarantee full trail coverage. No fabricated route is drawn when a route file is absent.

## Cleaning, versions, and output

```text
data/raw/                         Original CSV files, read only
data/trails/trails.json            Sources, area bounds, and optional trail configuration
data/processed/observations.parquet
data/processed/observation_sources.parquet
data/processed/quality_report.json
data/processed/manifest.json
```

CSV files are read as UTF-8 or UTF-8-BOM with standard quoting and embedded newlines. Malformed rows are never silently skipped. Required columns are id, latitude, longitude, observed_on, and iconic_taxon_name. Missing columns, malformed rows, and blank IDs produce errors identifying the file and cause; missing optional columns are supported.
Original fields are retained as text without being overwritten. Derived columns have explicit names, including observation_id, taxon_key, latitude_num, observed_date, year, month, is_mappable, and is_sensitive. String IDs never pass through floating-point conversion.

For conflicting rows with the same ID, the latest known export time wins; a known time takes precedence over an unknown one. Ties or entirely unknown times are resolved by lexicographic source_id order, then the raw row's SHA-256, independently of file traversal or row order. The report includes conflict counts, selected sources, the selection rule, quality/category counts, IDs outside each source's bounds, and missing fields. Exclusion reasons can overlap; the final mappable count is reported separately.

After adding or replacing a CSV, or changing source configuration, rerun:

```bash
python scripts/prepare_data.py
```

The manifest's dataset_version is derived from input file content hashes, the complete configuration, and processing parameters. Identical inputs retain the same version. Changed inputs or configuration produce a new version, and the app loads it on the next interaction or refresh without relying on a TTL. Moving a slider filters cached Parquet data; it does not reprocess CSV files.
Preprocessing stages temporary files before publishing the four outputs. The app asks users to retry while publication is in progress. If a forcibly terminated process leaves an empty `data/processed/.preparing` directory, confirm that no preparation process is running, remove the marker, and rerun preparation.
When changing cleaning semantics, increment SCHEMA_VERSION in `preprocessing.py` and regenerate the dataset.

Environment variables can select another configuration and prepared dataset for testing or multiple local snapshots. Explicit CLI paths are relative to the current working directory; default paths are anchored to the repository used for the editable installation:

```bash
ECOMAP_CONFIG=/path/to/trails.json ECOMAP_DATA_DIR=/path/to/processed python -m streamlit run app.py
```

## Basemap and validation scope

The basemap uses official OpenStreetMap raster tiles requested directly by the browser as needed. The local `static/osm-style.json` supplies the style; no paid token is required. Attribution remains visible in the app and map. The browser sends normal Referer headers and uses HTTP caching; tiles are not downloaded in bulk or prefetched.
Follow the [OSM Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/). The public service is provided on a best-effort basis; choose a suitable tile service if usage grows.
To change providers, edit the local style or set `ECOMAP_MAP_STYLE` to another compatible style URL, and update the attribution accordingly.
The map appears automatically on first load, with connection help below it. If the network fails, enable offline mode under Map display & connection help. The view stays on the study area and retains observation points; filtering and the table remain available. Browser-side tile failures are not detected automatically. Browsers without WebGL can still use the table.

The map uses stable layer IDs and a chart key for each area. Its initial view is calculated from the full study-area/trail bounds, Web Mercator projection, and map dimensions, with 32 pixels of padding. The area polygon overlay that could expand into a star-shaped artifact has been removed; real trail lines use explicit pixel-unit constants. Category and month changes do not recenter the map on the remaining points, and empty results share the same initial view. Preserving a manually panned or zoomed view across interactions has not been verified and is not guaranteed.

Validation used the existing `cse583` environment: Python 3.10.0, Streamlit 1.65.0, PyDeck 0.9.3, pandas 2.3.3, pyarrow 23.0.1, and pytest 8.4.2.
pytest is restricted to 8.x because the installed pytest 9.2.0 failed during initialization under this Python 3.10.0 environment.
Streamlit was started successfully. The homepage, health endpoint, and local style file returned HTTP 200; an OSM tile covering Wallace Falls returned a valid PNG.
All 29 pytest tests passed, and `pip check` found no dependency conflicts. Streamlit AppTest verified the real dataset's default result, 281 observations for October, and zero results with the map retained after clearing categories. Clearly labeled synthetic fixtures cover area switching, cache refresh, linked controls, empty results, a single year, unknown dates, and missing data.
After the map fix, temporary Chromium with software WebGL and a 1440 by 1100 viewport verified the initial rendering: the OSM basemap and observation points appear without a click, the star-shaped artifact is absent, the complete study bounds fit in view, and tile requests succeed. The temporary browser and its shared libraries were extracted only under `/tmp` and are not runtime dependencies. Other devices/GPUs, hover behavior, and view preservation after dragging have not been verified.

API checks used the matching [Streamlit PyDeck documentation](https://docs.streamlit.io/1.65.0/develop/api-reference/charts/st.pydeck_chart), [caching documentation](https://docs.streamlit.io/develop/concepts/architecture/caching), and [PyDeck documentation](https://deckgl.readthedocs.io/en/latest/deck.html). Charts use `width="stretch"`.

## Code structure and tests

| File | Responsibility |
| --- | --- |
| `app.py` | English interface, controls, results, and provenance |
| `src/ecomap/config.py` | Paths and source/area configuration validation |
| `src/ecomap/preprocessing.py` | Strict ingestion, cleaning, deduplication, source links, and versioned output |
| `src/ecomap/data.py` | Replaceable data access, versioned caching, area selection, and trail loading |
| `src/ecomap/filters.py` | Pure filtering functions without UI dependencies |
| `src/ecomap/taxonomy.py` | Category keys, English labels, and stable colors |
| `src/ecomap/map_view.py` | Observation/trail layers and the initial area view |
| `scripts/prepare_data.py` | Preprocessing CLI |
| `tests/` | Synthetic fixtures and data, filtering, map-layer, and AppTest behavior tests |

```bash
python -m pytest
python -m pip check
```

Tests cover the same month across years, categories combined with month filters, empty category selections, quality filters, unknown dates, location privacy, invalid coordinates, UTF-8-BOM and quoted newlines, duplicate IDs across sources, conflict precedence, version updates, empty datasets, and linked page controls.
All fixtures are generated in temporary directories, do not require real CSV files, and never enter `data/processed`. GitHub Actions runs the same test suite.
Data access and PyDeck layer construction remain independent, making future database access or prediction layers easier to add. This version does not introduce extra frameworks, a database, GeoPandas, or ML dependencies.

## Contributors

- Yiyang Ge
- Jessie Wei
- Wenjun Dang
- Hua Xu
