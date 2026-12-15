# EcoMap · Beyond Hiking

EcoMap is a UW CSE 583 project for exploring historical iNaturalist observations around Seattle hiking trails. The site combines the Beyond Hiking landing page with an interactive Streamlit map.

## Open the website

You need Python 3.11 or later and an internet connection to install dependencies.

Clone the repository and enter the project folder

```bash
git clone https://github.com/hzgyy/EcoMap.git
cd EcoMap
```

Create and activate a virtual environment

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies, prepare the included observation data, and start the site

```bash
python -m pip install -r requirements.txt
python scripts/prepare_data.py
python -m streamlit run app.py
```

Open **http://127.0.0.1:8501** in your browser. If Streamlit prints a different local URL, use that URL instead. Keep the terminal running while using the site. Press **Ctrl+C** to stop it.

If you use Conda, you can instead run `conda env create -f environment.yaml`, then `conda activate cse583`. Prepare the data and start Streamlit with the commands above.

## Explore the site

1. Scroll down the **Beyond Hiking** homepage to see Mount Si, Twin Falls, Rattlesnake, and Wallace Falls.
2. Select a trail card to open its EcoMap study area. Use **All trails** to return to the homepage.
3. Use the sidebar to filter observations by category, month, year, and quality.
4. Click a map point to highlight its category and bring the matching record to the top of the table. Other categories turn gray. Use **Clear highlight** to reset.
5. Expand a card under **Map categories** to see counts for the current filters. The records table links to the original iNaturalist observations.

Observations are historical reports. Counts do not represent animal populations, density, or encounter probabilities. Private and obscured locations and invalid coordinates are excluded.

## Data and troubleshooting

- Run commands from the repository root so Streamlit can find the data and map style.
- If the map has no observations, run `python scripts/prepare_data.py` and check the report in `data/processed/`. Check the sidebar filters as well.
- If map tiles fail to load, open **Map display & connection help** and enable **Hide online basemap (offline mode)**. The observation points and table remain available.
- To add data, place a CSV in `data/raw/`, update the sources and areas in `data/trails/trails.json`, then run the preparation command again. Bounds use `[west, south, east, north]`.

## Project structure

```text
app.py                    Streamlit entry point
src/ecomap/
  frontend/               Homepage HTML, CSS, JavaScript, and illustrations
  site.py                 Landing page integration
  map_view.py             PyDeck map layers
  data.py                 Snapshot loading
  preprocessing.py        CSV cleaning and preparation
  filters.py              Observation filters
  taxonomy.py             Category labels and colors
  styles.py               Interface styling
data/raw/                 iNaturalist CSV exports
data/trails/trails.json   Sources and study areas
data/processed/           Generated snapshots and reports
scripts/prepare_data.py   Data preparation command
static/osm-style.json     Basemap style
tests/                    Automated tests
design/                   Design documents
```

## Run tests

```bash
python -m pytest
```
