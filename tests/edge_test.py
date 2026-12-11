#In branch "frontend", test the web page can be opened rightly.
#Smoke test for frontend page
def test_frontend_smoke(page):
    """
    author: keikoyuniki0511
    reviewer: jessiw31-ctrl
    category: smoke test
    """
    page.goto("http://localhost:8000/frontend/index.html")
    assert page.locator("#route-content").is_visible()

import pandas as pd

df = pd.read_csv("/src/inatural_data/twin_fall_ecodata.csv")

#One-shot test for species record
def test_species_record():
    """
    author: keikoyuniki0511
    reviewer: WenjunD5
    category: one-shot test
    """
    record = df.loc[df["id"] == 318289642]
    assert len(record) == 1
    assert record.iloc[0]["scientific_name"] == "Prophysaon foliolatum"

#edge test for missing data and invalid coordinates
def test_missing_data():
    """
    author: keikoyuniki0511
    reviewer: jessiw31-ctrl
    category: edge test
    """
    names = df["common_name"].fillna(df["scientific_name"])
    assert names.notna().all()
    assert df["latitude"].between(-90, 90).all()
    assert df["longitude"].between(-180, 180).all()

#pattern test for url
def test_url_pattern():
    """
    author: keikoyuniki0511
    reviewer: hzgyy
    category: pattern test
    """
    for _, row in df.iterrows():
        expected = f"https://www.inaturalist.org/observations/{row['id']}"
        assert row["url"] == expected
