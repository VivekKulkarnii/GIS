"""
fetch_facilities.py
─────────────────────────────────────────────────────────
Download point-of-interest (facility) locations from OpenStreetMap
using OSMnx's  ``features_from_place`` API.

Supports all facility types defined in ``config.FACILITY_TYPES``.

Output GeoDataFrame columns:
    facility_id | facility_type | name | geometry (Point)
"""

import os
import geopandas as gpd
import osmnx as ox

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config


def fetch_facilities(city: str = None,
                     facility_type: str = "healthcare") -> gpd.GeoDataFrame:
    """
    Download facility locations for *facility_type* in *city*.

    Parameters
    ----------
    city : str
        Place name (default from config).
    facility_type : str
        Key into ``config.FACILITY_TYPES``.

    Returns
    -------
    GeoDataFrame of Point geometries (projected to config CRS).
    """
    city = city or config.DEFAULT_CITY
    ftype = config.FACILITY_TYPES[facility_type]

    cache_dir = os.path.join(config.RAW_DATA_DIR, "facilities")
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, f"{facility_type}.geojson")

    # ── Try cache first ─────────────────────────────────────
    if os.path.exists(cache_path):
        print(f"[B1] Loading cached facilities: {cache_path}")
        gdf = gpd.read_file(cache_path)
        return gdf.to_crs(config.DEFAULT_CRS)

    # ── Download from OSM ───────────────────────────────────
    print(f"[B1] Downloading {ftype['label']} facilities for '{city}' ...")
    tags = ftype["osm_tags"]

    gdf = ox.features_from_place(city, tags=tags)

    # Keep only point geometries (or compute centroid for polygons)
    gdf = gdf.copy()
    non_point = gdf.geometry.geom_type != "Point"
    if non_point.any():
        gdf.loc[non_point, "geometry"] = gdf.loc[non_point].geometry.centroid

    # Standardise columns
    gdf = gdf.reset_index()
    gdf["facility_type"] = facility_type
    if "name" not in gdf.columns:
        gdf["name"] = ftype["label"]
    gdf["name"] = gdf["name"].fillna(ftype["label"])
    gdf["facility_id"] = [f"F{str(i).zfill(5)}" for i in range(len(gdf))]

    result = gdf[["facility_id", "facility_type", "name", "geometry"]].copy()
    result = gpd.GeoDataFrame(result, geometry="geometry", crs=gdf.crs)

    # Cache as GeoJSON (WGS 84 for portability)
    result.to_crs("EPSG:4326").to_file(cache_path, driver="GeoJSON")
    print(f"[B1] Cached {len(result)} facilities -> {cache_path}")

    return result.to_crs(config.DEFAULT_CRS)


def fetch_all_facilities(city: str = None) -> gpd.GeoDataFrame:
    """Download facilities for **all** configured types and concatenate."""
    city = city or config.DEFAULT_CITY
    frames = []
    for ftype in config.FACILITY_TYPES:
        try:
            gdf = fetch_facilities(city=city, facility_type=ftype)
            frames.append(gdf)
        except Exception as exc:
            print(f"[B1] Warning: could not fetch {ftype}: {exc}")
    if not frames:
        raise RuntimeError("No facilities could be fetched for any type.")
    return gpd.GeoDataFrame(pd.concat(frames, ignore_index=True),
                            crs=frames[0].crs)


# Needed for fetch_all_facilities concat
import pandas as pd

# ── CLI helper ──────────────────────────────────────────────
if __name__ == "__main__":
    gdf = fetch_facilities()
    print(gdf.head())
    print(f"Total facilities: {len(gdf)}")
