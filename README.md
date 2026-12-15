# EcoMap

EcoMap is a UW CSE 583 project for exploring historical iNaturalist observations around Seattle hiking study areas. It uses Python, Streamlit, PyDeck, pandas, and local Parquet snapshots.

## Explore

The main branch provides a map with four study areas: Mount Si, Twin Falls, Rattlesnake Ledge, and Wallace Falls. Use the sidebar to choose an area and filter observations by category, month, year, and quality. The map, summary metrics, and records table reflect the active filters.

The [integration branch](https://github.com/hzgyy/EcoMap/tree/codex/ecomap-integration) adds the Beyond Hiking landing page with four flat landscape illustrations, links to each study area, map category highlighting, and selection of the matching table row.

Observations are historical reports. Counts do not estimate animal populations, density, or encounter probabilities. Sensitive locations and invalid coordinates are excluded.

## Run locally

Use Python 3.10 or later. From the repository root, run

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/prepare_data.py
python -m streamlit run app.py
```

Open http://127.0.0.1:8501. Stop the server with Ctrl+C. On Windows, activate the environment with `.venv\Scripts\activate`.

With Conda, you can also create the environment using `conda env create -f environment.yaml` and activate it with `conda activate cse583`.

Start Streamlit from the repository root so the local map style and data paths resolve correctly.

## Project structure

```text
app.py                      Streamlit entry point
src/ecomap/
  config.py                 Study-area configuration
  data.py                   Snapshot and source loading
  preprocessing.py          CSV cleaning and snapshot preparation
  filters.py                Observation filters
  map_view.py               PyDeck map layers and camera
  taxonomy.py               Category labels and colors
  styles.py                 Interface styling
data/
  raw/                      iNaturalist CSV exports
  trails/trails.json        Sources, study areas, and bounds
  processed/                Generated Parquet files and reports
scripts/prepare_data.py     Data preparation command
static/osm-style.json       Basemap style
tests/                      Automated tests
design/                     Project design documents
```

The integration branch also includes `src/ecomap/frontend/` for the landing page and illustrations, and `src/ecomap/site.py` for embedding its assets.

## Data preparation

The configuration in `data/trails/trails.json` maps source IDs to CSV files and study areas. Bounds use `[west, south, east, north]`. The repository includes CSV exports for the four areas.

To add or update data, place the CSV in `data/raw/`, update the source and area entries, and run

```bash
python scripts/prepare_data.py
```

Generated snapshots and reports are stored in `data/processed/`. The app uses the configured sources and excludes private or obscured locations. Missing accuracy values remain unknown.

## Tests

```bash
python -m pytest
```

The integration branch removes legacy tests that referenced a missing CSV and includes navigation and map tests. The map uses an online basemap by default. If tiles fail to load, use the offline display option in the app.
