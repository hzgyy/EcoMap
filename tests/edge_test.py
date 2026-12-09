import pandas as pd

def test_missing_species_name():
    df = pd.read_csv("twin_fall_ecodata.csv")

def test_empty_data():
    assert not df.empty

def test_duplicate_id():
    assert df["id"].is_unique

def test_missing_name():
    names = df["common_name"].fillna(df["scientific_name"])
    assert names.notna().all()

def test_invalid_coordinates():
    assert df["latitude"].between(-90, 90).all()
    assert df["longitude"].between(-180, 180).all()


