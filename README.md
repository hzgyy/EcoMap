# EcoMap

EcoMap combines a Seattle hiking-trail landing page with an interactive map of historical wildlife observations. The landing page is built from the Beyond Hiking HTML, CSS, and JavaScript and is packaged inside `src/ecomap/frontend/`. Selecting any trail card opens the EcoMap map view in the same Streamlit app.

## Run locally

Install the project dependencies and start the Streamlit app from the repository root:

```sh
python -m pip install -e .
python -m streamlit run app.py
```

The app opens on the Beyond Hiking landing page. Select Mount Si, Twin Falls, Rattlesnake, or Wallace Falls to open the corresponding EcoMap study area. Use **All trails** to return home.

Prepare the observation snapshot before running the app if it is missing or the raw data has changed.

```sh
python scripts/prepare_data.py
```

## Project layout

```text
app.py                         Streamlit entry point and observation map
src/ecomap/                    EcoMap data, filtering, map, and page helpers
src/ecomap/frontend/           Landing page HTML, CSS, JS, and image
data/trails/trails.json        Observation sources and study-area configuration
scripts/prepare_data.py        Prepare the local observation data snapshot
```

To add observation coverage for another trail, add its source and area to `data/trails/trails.json`, then prepare the data snapshot with `python scripts/prepare_data.py`.
