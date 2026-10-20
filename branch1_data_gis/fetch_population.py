"""
fetch_population.py
─────────────────────────────────────────────────────────
Load or generate population data for each zone.

Strategy:
  1. If a CSV with (zone_id, population) exists in data/raw/population/,
     merge it into the zones GeoDataFrame.
  2. Otherwise, generate **synthetic** population proportional to zone
     area with realistic noise (suitable for demo / presentation).

Output column added:  population (int)
"""

import os
import numpy as np
import pandas as pd
import geopandas as gpd

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config


def _generate_synthetic_population(zones: gpd.GeoDataFrame,
                                   base_density: float = 15000,
                                   seed: int = 42) -> pd.Series:
    """
    Create realistic-looking population figures for every zone.

    Uses zone area (km²) × base density × log-normal noise so that
    some zones are dense urban cores while others are sparse periphery.

    Parameters
    ----------
    zones : GeoDataFrame
        Must be in a **projected** CRS so .area returns m².
    base_density : float
        People per km² baseline.
    seed : int
        Random seed for reproducibility.

    Returns
    -------
    pd.Series of integer population values, indexed like *zones*.
    """
    rng = np.random.default_rng(seed)
    area_km2 = zones.geometry.area / 1e6            # m² → km²
    noise = rng.lognormal(mean=0, sigma=0.6, size=len(zones))
    pop = (area_km2 * base_density * noise).astype(int)
    pop = pop.clip(lower=100)                        # minimum 100 people
    return pop


def load_population(zones: gpd.GeoDataFrame,
                    csv_path: str = None) -> gpd.GeoDataFrame:
    """
    Attach population data to zones.

    Parameters
    ----------
    zones : GeoDataFrame
        Zone polygons with a ``zone_id`` column.
    csv_path : str | None
        Optional CSV with columns ``zone_id, population``.

    Returns
    -------
    GeoDataFrame with a new ``population`` column.
    """
    pop_dir = os.path.join(config.RAW_DATA_DIR, "population")
    os.makedirs(pop_dir, exist_ok=True)

    # ── 1. Try explicit CSV path ───────────────────────────
    if csv_path and os.path.exists(csv_path):
        print(f"[B1] Loading population from {csv_path}")
        df = pd.read_csv(csv_path)
        zones = zones.merge(df[["zone_id", "population"]], on="zone_id", how="left")
        zones["population"] = zones["population"].fillna(0).astype(int)
        return zones

    # ── 2. Try any CSV already in the pop dir with population column ─
    for fname in os.listdir(pop_dir):
        if fname.endswith(".csv"):
            fp = os.path.join(pop_dir, fname)
            df = pd.read_csv(fp)
            if "population" in df.columns and "zone_id" in df.columns:
                print(f"[B1] Found population CSV: {fp}")
                zones = zones.merge(df[["zone_id", "population"]], on="zone_id", how="left")
                zones["population"] = zones["population"].fillna(0).astype(int)
                return zones

    # ── 3. Generate synthetic population ───────────────────
    print("[B1] No population data found -- generating synthetic population ...")
    zones["population"] = _generate_synthetic_population(zones)

    # Cache for reproducibility
    out_csv = os.path.join(pop_dir, "synthetic_population.csv")
    zones[["zone_id", "population"]].to_csv(out_csv, index=False)
    print(f"[B1] Saved synthetic population -> {out_csv}")

    return zones


# ── CLI helper ──────────────────────────────────────────────
if __name__ == "__main__":
    from fetch_boundaries import load_boundaries

    zones = load_boundaries()
    zones = load_population(zones)
    print(zones[["zone_id", "population"]].head(10))
    print(f"Total population: {zones['population'].sum():,}")
