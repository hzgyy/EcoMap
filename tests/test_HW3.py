# HW3 
import pandas as pd
from ecomap.filters import filter_observations

def test_wildlife_data():
    """
    author: WenjunD5
    reviewer: jessiw31-ctrl
    category: smoke test
    """
    df = pd.read_csv("src/inatural_data/Mount_Si_observations.csv")

    assert not df.empty

    

def test_wildlife_match():
    """
    author: WenjunD5
    reviewer: hzgyy
    category: one-shot test
    """
    df = pd.read_csv("src/inatural_data/Mount_Si_observations.csv")
    result = df[df['id'] == 335286881] 

    assert len(result) == 1
    assert result.iloc[0]['user_login'] == 'georgoshawk11'



def test_empty_dataset(clean):
    """
    author: WenjunD5
    reviewer: keikoyuniki0511-coder
    category: edge test
    """
    df = clean.head(0).copy()
    result = filter_observations(
        df,
        categories=list(clean["category"].unique()),
        quality_grades=["research", "needs_id"],
        month=None,
        year_range=None
    )
    assert result.empty
    


def test_range():
    """
    author: WenjunD5
    reviewer: keikoyuniki0511-coder
    category: pattern test
    """
    df = pd.read_csv("src/inatural_data/Mount_Si_observations.csv")

    assert df['latitude'].between(-90, 90).all()
    assert df['longitude'].between(-180, 180).all()
