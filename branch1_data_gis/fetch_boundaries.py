"""
fetch_boundaries.py
─────────────────────────────────────────────────────────
Load administrative-zone boundary polygons for the target city.

Supports three sources (tried in order):
  1. A local Shapefile / GeoJSON in  data/raw/boundaries/
  2. Download via OSMnx  ox.geocode_to_gdf()  for the city outline,
     then subdivide into a hexagonal grid as synthetic "zones".

The output is a GeoDataFrame with columns:
    zone_id  |  zone_name  |  geometry (Polygon)
"""

import os
import geopandas as gpd
import numpy as np
from shapely.geometry import box, Polygon
import osmnx as ox

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config


def _create_grid_zones(boundary_gdf: gpd.GeoDataFrame,
                       cell_size_m: float = 2000) -> gpd.GeoDataFrame:
    """
    Create a square-grid overlay on the city boundary.

    Parameters
    ----------
    boundary_gdf : GeoDataFrame
        City boundary polygon (projected CRS).
    cell_size_m : float
        Grid cell side length in metres (default 2 km).

    Returns
    -------
    GeoDataFrame with zone_id, zone_name, geometry columns.
    """
    minx, miny, maxx, maxy = boundary_gdf.total_bounds
    cols = np.arange(minx, maxx, cell_size_m)
    rows = np.arange(miny, maxy, cell_size_m)

    polygons = []
    for x in cols:
        for y in rows:
            polygons.append(box(x, y, x + cell_size_m, y + cell_size_m))

    grid = gpd.GeoDataFrame(geometry=polygons, crs=boundary_gdf.crs)

    # Clip grid to the actual city boundary
    city_union = boundary_gdf.geometry.union_all()
    grid["geometry"] = grid.intersection(city_union)
    grid = grid[~grid.is_empty].reset_index(drop=True)

    grid["zone_id"] = [f"Z{str(i).zfill(4)}" for i in range(len(grid))]
    grid["zone_name"] = [f"Zone {i}" for i in range(len(grid))]

    return grid[["zone_id", "zone_name", "geometry"]]


def load_boundaries(city: str = None,
                    local_path: str = None,
                    cell_size_m: float = 2000) -> gpd.GeoDataFrame:
    """
    Load or generate zone boundaries.

    Parameters
    ----------
    city : str
        City name for OSMnx geocoding (default from config).
    local_path : str | None
        Path to a local Shapefile / GeoJSON.  If provided the file is
        read directly; otherwise OSMnx is used.
    cell_size_m : float
        Grid cell side when generating synthetic zones.

    Returns
    -------
    GeoDataFrame  — zone polygons in the project CRS.
    """
    city = city or config.DEFAULT_CITY

    # ── 1. Try local file ───────────────────────────────────
    boundaries_dir = os.path.join(config.RAW_DATA_DIR, "boundaries")
    os.makedirs(boundaries_dir, exist_ok=True)

    if local_path and os.path.exists(local_path):
        print(f"[B1] Loading boundaries from local file: {local_path}")
        gdf = gpd.read_file(local_path)
        gdf = gdf.to_crs(config.DEFAULT_CRS)
        if "zone_id" not in gdf.columns:
            gdf["zone_id"] = [f"Z{str(i).zfill(4)}" for i in range(len(gdf))]
        if "zone_name" not in gdf.columns:
            gdf["zone_name"] = [f"Zone {i}" for i in range(len(gdf))]
        return gdf[["zone_id", "zone_name", "geometry"]]

    # Check for any file already in the boundaries dir
    for fname in os.listdir(boundaries_dir):
        if fname.endswith((".geojson", ".shp")):
            fp = os.path.join(boundaries_dir, fname)
            print(f"[B1] Found local boundary file: {fp}")
            gdf = gpd.read_file(fp)
            gdf = gdf.to_crs(config.DEFAULT_CRS)
            if "zone_id" not in gdf.columns:
                gdf["zone_id"] = [f"Z{str(i).zfill(4)}" for i in range(len(gdf))]
            if "zone_name" not in gdf.columns:
                gdf["zone_name"] = [f"Zone {i}" for i in range(len(gdf))]
            return gdf[["zone_id", "zone_name", "geometry"]]

    # ── 2. Download city outline via OSMnx  →  generate grid ─
    print(f"[B1] Downloading city boundary for '{city}' via OSMnx ...")
    city_gdf = ox.geocode_to_gdf(city)
    city_gdf = city_gdf.to_crs(config.DEFAULT_CRS)

    print(f"[B1] Generating {cell_size_m}m grid zones ...")
    zones = _create_grid_zones(city_gdf, cell_size_m=cell_size_m)

    # Cache for next run
    out_path = os.path.join(boundaries_dir, "zones_grid.geojson")
    zones.to_crs("EPSG:4326").to_file(out_path, driver="GeoJSON")
    print(f"[B1] Cached boundary grid -> {out_path}")

    return zones


# ── CLI helper ──────────────────────────────────────────────
if __name__ == "__main__":
    gdf = load_boundaries()
    print(gdf.head())
    print(f"Total zones: {len(gdf)}")
