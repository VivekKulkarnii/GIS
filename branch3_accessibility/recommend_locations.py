"""
recommend_locations.py
─────────────────────────────────────────────────────────
Select candidate locations for new facilities.

Strategy:
  1. Take the top-N priority zones.
  2. Within each zone, find road-network intersections (degree ≥ 3)
     that are **furthest** from any existing facility — these are
     the most "underserved" points with good road access.
  3. Return the top-K candidates per zone as a GeoDataFrame.
"""

import os
import numpy as np
import geopandas as gpd
import networkx as nx
import osmnx as ox
from shapely.geometry import Point

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config


def recommend(zones: gpd.GeoDataFrame,
              facilities: gpd.GeoDataFrame,
              G: nx.MultiDiGraph,
              top_n: int = None,
              top_k: int = None) -> gpd.GeoDataFrame:
    """
    Generate recommended facility locations.

    Parameters
    ----------
    zones : GeoDataFrame
        Must include ``priority_rank``.
    facilities : GeoDataFrame
        Existing facilities (projected CRS, Point).
    G : nx.MultiDiGraph
        Road network (projected).
    top_n : int
        Number of high-priority zones to consider.
    top_k : int
        Candidate locations per zone.

    Returns
    -------
    GeoDataFrame — Point geometries of recommended sites with columns:
        rec_id, zone_id, priority_score, geometry
    """
    top_n = top_n or config.TOP_N_PRIORITY_ZONES
    top_k = top_k or config.TOP_K_CANDIDATES

    print(f"[B3] Selecting candidates: top {top_n} zones x {top_k} per zone ...")

    priority_zones = zones.nsmallest(top_n, "priority_rank")

    fac_nodes = set(
        ox.nearest_nodes(G,
                         facilities.geometry.x.values,
                         facilities.geometry.y.values)
    )

    from scipy.spatial import cKDTree

    # Build spatial tree for facilities for fast nearest-neighbor distance queries
    fac_coords = np.column_stack([facilities.geometry.x.values, facilities.geometry.y.values])
    fac_tree = cKDTree(fac_coords) if len(fac_coords) > 0 else None

    # Pre-extract road intersection nodes (degree >= 3)
    intersections = [
        (node, Point(data["x"], data["y"]), data["x"], data["y"])
        for node, data in G.nodes(data=True)
        if G.degree(node) >= 3 and node not in fac_nodes
    ]

    candidates = []
    rec_counter = 0

    for _, zone in priority_zones.iterrows():
        zone_poly = zone.geometry
        minx, miny, maxx, maxy = zone_poly.bounds

        # Fast bounding-box check first, then polygon contains
        nodes_in_zone = []
        for node, pt, x, y in intersections:
            if minx <= x <= maxx and miny <= y <= maxy:
                if zone_poly.contains(pt):
                    nodes_in_zone.append((node, pt, x, y))

        if not nodes_in_zone:
            # Fallback: use centroid of zone
            centroid = zone_poly.centroid
            candidates.append({
                "rec_id": f"R{str(rec_counter).zfill(4)}",
                "zone_id": zone["zone_id"],
                "priority_score": zone["priority_score"],
                "geometry": centroid,
            })
            rec_counter += 1
            continue

        # Score each intersection by distance to nearest existing facility using cKDTree
        scored = []
        for node, pt, x, y in nodes_in_zone:
            min_dist = fac_tree.query([x, y])[0] if fac_tree is not None else 1000.0
            scored.append((node, pt, min_dist))

        # Take top-K furthest from existing facilities
        scored.sort(key=lambda item: item[2], reverse=True)
        for node, pt, dist in scored[:top_k]:
            candidates.append({
                "rec_id": f"R{str(rec_counter).zfill(4)}",
                "zone_id": zone["zone_id"],
                "priority_score": zone["priority_score"],
                "geometry": pt,
            })
            rec_counter += 1

    rec_gdf = gpd.GeoDataFrame(candidates, crs=zones.crs)

    # Save
    out_path = os.path.join(config.PROCESSED_DATA_DIR, "recommendations.geojson")
    rec_gdf.to_crs("EPSG:4326").to_file(out_path, driver="GeoJSON")
    print(f"[B3] {len(rec_gdf)} recommended locations -> {out_path}")

    return rec_gdf
