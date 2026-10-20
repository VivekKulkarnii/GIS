"""
generate_historical.py
─────────────────────────────────────────────────────────
Generate synthetic historical demand data per zone for training
the ML model.

Demand is modelled as:
    demand_i = α · population_i  +  β · (1 / (1 + num_facilities_i))  +  ε

where ε is Gaussian noise.  This captures the intuition that demand
rises with population and with scarcity of existing facilities.
"""

import os
import numpy as np
import pandas as pd
import geopandas as gpd

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config


def generate_demand(zones: gpd.GeoDataFrame,
                    alpha: float = 0.02,
                    beta: float = 500,
                    noise_std: float = 50,
                    seed: int = 42) -> gpd.GeoDataFrame:
    """
    Attach a synthetic ``demand`` column to *zones*.

    Parameters
    ----------
    zones : GeoDataFrame
        Must contain ``population`` and ``num_facilities``.
    alpha : float
        Population coefficient.
    beta : float
        Facility-scarcity coefficient.
    noise_std : float
        Standard deviation of Gaussian noise.
    seed : int
        Random seed.

    Returns
    -------
    GeoDataFrame with an added ``demand`` column (int, ≥ 0).
    """
    rng = np.random.default_rng(seed)
    pop = zones["population"].values.astype(float)
    nf = zones["num_facilities"].values.astype(float)

    demand = (alpha * pop
              + beta * (1 / (1 + nf))
              + rng.normal(0, noise_std, size=len(zones)))
    demand = np.clip(demand, 0, None).astype(int)

    zones = zones.copy()
    zones["demand"] = demand

    # Cache
    out_path = os.path.join(config.RAW_DATA_DIR, "population",
                            "synthetic_demand.csv")
    zones[["zone_id", "demand"]].to_csv(out_path, index=False)
    print(f"[B2] Synthetic demand generated -> {out_path}")
    return zones
