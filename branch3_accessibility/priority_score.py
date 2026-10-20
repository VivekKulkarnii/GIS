"""
priority_score.py
─────────────────────────────────────────────────────────
Compute a Multi-Criteria Decision Analysis (MCDA) priority score
for every zone:

    priority_i = w_d · D̂_i  +  w_g · Ĝ_i  +  w_a · (1 − Â_i)

where D̂, Ĝ, Â are min–max normalised demand, gap, accessibility
respectively, and w_d + w_g + w_a = 1.
"""

import numpy as np
import geopandas as gpd
from sklearn.preprocessing import MinMaxScaler

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config


def compute_priority(zones: gpd.GeoDataFrame,
                     weights: dict = None) -> gpd.GeoDataFrame:
    """
    Add ``priority_score`` (float 0–1) and ``priority_rank`` (int) columns.

    Parameters
    ----------
    zones : GeoDataFrame
        Must contain ``predicted_demand``, ``infrastructure_gap``,
        ``accessibility``.
    weights : dict
        Keys: demand, gap, accessibility.  Defaults to config values.

    Returns
    -------
    GeoDataFrame with priority columns added.
    """
    weights = weights or config.DEFAULT_WEIGHTS
    w_d = weights["demand"]
    w_g = weights["gap"]
    w_a = weights["accessibility"]

    print(f"[B3] Priority weights -- demand={w_d}, gap={w_g}, access={w_a}")

    zones = zones.copy()

    # Min-max normalise the three inputs
    scaler = MinMaxScaler()
    cols = ["predicted_demand", "infrastructure_gap", "accessibility"]
    scaled = scaler.fit_transform(zones[cols].values)

    norm_demand = scaled[:, 0]
    norm_gap = scaled[:, 1]
    norm_access = scaled[:, 2]

    # Priority = high demand + high gap + LOW accessibility
    zones["priority_score"] = (
        w_d * norm_demand
        + w_g * norm_gap
        + w_a * (1 - norm_access)
    )

    # Rank (1 = highest priority)
    zones["priority_rank"] = zones["priority_score"].rank(
        ascending=False, method="min"
    ).astype(int)

    print(f"[B3] Priority -- "
          f"min={zones['priority_score'].min():.3f}, "
          f"max={zones['priority_score'].max():.3f}")

    return zones
