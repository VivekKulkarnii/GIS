"""
feature_engineering.py
─────────────────────────────────────────────────────────
Build a flat feature matrix from the enriched zones GeoDataFrame
produced by Branch 1.

Each row = one zone.  Features capture demographics, facility
density, and (later) accessibility-related metrics.
"""

import numpy as np
import pandas as pd
import geopandas as gpd


def build_features(zones: gpd.GeoDataFrame) -> pd.DataFrame:
    """
    Extract a tabular feature matrix from *zones*.

    Expected input columns (from Branch 1 output):
        zone_id, population, area_km2, population_density,
        num_facilities, facility_per_capita

    Returns
    -------
    pd.DataFrame with zone_id as index and numeric feature columns.
    """
    feature_cols = [
        "population",
        "population_density",
        "area_km2",
        "num_facilities",
        "facility_per_capita",
    ]

    df = zones[["zone_id"] + feature_cols].copy()
    df = df.set_index("zone_id")

    # Handle infinities / NaNs that may arise from zero-area zones
    df.replace([np.inf, -np.inf], np.nan, inplace=True)
    df.fillna(0, inplace=True)

    print(f"[B2] Feature matrix: {df.shape[0]} zones x {df.shape[1]} features")
    return df
