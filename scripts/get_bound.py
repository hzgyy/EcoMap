import pandas as pd
from pathlib import Path

for file in Path("data/raw").glob("*.csv"):
    df = pd.read_csv(file)

    lat = pd.to_numeric(df["latitude"], errors="coerce")
    lon = pd.to_numeric(df["longitude"], errors="coerce")

    valid = lat.between(-90, 90) & lon.between(-180, 180)

    bounds = [
        lon[valid].min(),
        lat[valid].min(),
        lon[valid].max(),
        lat[valid].max()
    ]

    print(file.name)
    print(bounds)