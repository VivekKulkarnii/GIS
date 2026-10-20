"""
gis_preprocessing.py
─────────────────────────────────────────────────────────
Master pre-processing module that:
  1. Ensures all layers share a common projected CRS.
  2. Performs a spatial join  (facilities → zones)  to count
     how many facilities fall inside each zone.
  3. Computes derived columns  (area_km2, facility_per_capita).
  4. Saves the enriched zones and clipped facilities as processed
     GeoJSON files.
"""

import os
import geopandas as gpd
import networkx as nx

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config

from branch1_data_gis.fetch_boundaries import load_boundaries
from branch1_data_gis.fetch_population import load_population
from branch1_data_gis.fetch_facilities import fetch_facilities
from branch1_data_gis.fetch_road_network import load_road_network


def run_preprocessing(city: str = None,
                      facility_type: str = "healthcare") -> dict:
    """
    Execute the full Branch-1 pipeline and return processed data.

    Returns
    -------
    dict with keys:
        zones      – GeoDataFrame (projected CRS)
        facilities – GeoDataFrame (projected CRS)
        graph      – nx.MultiDiGraph (projected)
    """
    city = city or config.DEFAULT_CITY
    target_crs = config.DEFAULT_CRS

    # ── 1. Boundaries ──────────────────────────────────────
    print("\n== Branch 1 -- Step 1: Boundaries ==")
    zones = load_boundaries(city=city)
    zones = zones.to_crs(target_crs)

    # ── 2. Population ──────────────────────────────────────
    print("\n== Branch 1 -- Step 2: Population ==")
    zones = load_population(zones)

    # ── 3. Facilities ──────────────────────────────────────
    print("\n== Branch 1 -- Step 3: Facilities ==")
    facilities = fetch_facilities(city=city, facility_type=facility_type)
    facilities = facilities.to_crs(target_crs)

    # ── 4. Road network ───────────────────────────────────
    print("\n== Branch 1 -- Step 4: Road Network ==")
    G = load_road_network(city=city)

    # ── 5. Spatial join: count facilities per zone ─────────
    print("\n== Branch 1 -- Step 5: Spatial Join & Derived Columns ==")
    joined = gpd.sjoin(facilities, zones, how="inner", predicate="within")
    fac_counts = (joined.groupby("zone_id")
                        .size()
                        .reset_index(name="num_facilities"))

    zones = zones.merge(fac_counts, on="zone_id", how="left")
    zones["num_facilities"] = zones["num_facilities"].fillna(0).astype(int)

    # Derived columns
    zones["area_km2"] = zones.geometry.area / 1e6
    zones["population_density"] = zones["population"] / zones["area_km2"]
    zones["facility_per_capita"] = (
        zones["num_facilities"] / zones["population"].replace(0, 1)
    )

    # ── 6. Save processed outputs ─────────────────────────
    out_zones = os.path.join(config.PROCESSED_DATA_DIR, "zones.geojson")
    out_fac = os.path.join(config.PROCESSED_DATA_DIR, "facilities.geojson")

    zones.to_crs("EPSG:4326").to_file(out_zones, driver="GeoJSON")
    facilities.to_crs("EPSG:4326").to_file(out_fac, driver="GeoJSON")
    print(f"[B1] Saved processed zones    -> {out_zones}")
    print(f"[B1] Saved processed facilities -> {out_fac}")

    print(f"\n[B1] Preprocessing complete -- "
          f"{len(zones)} zones, {len(facilities)} facilities, "
          f"{G.number_of_nodes()} network nodes.")

    return {"zones": zones, "facilities": facilities, "graph": G}


# ── CLI helper ──────────────────────────────────────────────
if __name__ == "__main__":
    data = run_preprocessing()
    print(data["zones"][["zone_id", "population", "num_facilities",
                         "area_km2", "facility_per_capita"]].head(10))
