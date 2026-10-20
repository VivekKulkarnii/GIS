"""
nearest_facility.py
─────────────────────────────────────────────────────────
Compute the **network distance** from each zone centroid to its
nearest facility using the OSMnx / NetworkX road graph.

Falls back to Euclidean distance when a network path is unreachable.
"""

import numpy as np
import geopandas as gpd
import networkx as nx
import osmnx as ox


def compute_nearest_facility(zones: gpd.GeoDataFrame,
                             facilities: gpd.GeoDataFrame,
                             G: nx.MultiDiGraph) -> gpd.GeoDataFrame:
    """
    Add ``nearest_facility_dist`` (metres, network) and
    ``nearest_facility_id`` columns to *zones*.

    Parameters
    ----------
    zones : GeoDataFrame  (projected CRS)
    facilities : GeoDataFrame  (projected CRS, Point geometries)
    G : nx.MultiDiGraph  (projected, with 'length' edge attr)

    Returns
    -------
    GeoDataFrame with two new columns.
    """
    print("[B3] Computing nearest-facility network distances ...")

    # Zone centroids -> nearest graph nodes
    centroids = zones.geometry.centroid
    zone_nodes = ox.nearest_nodes(G, centroids.x.values, centroids.y.values)

    # Facility locations -> nearest graph nodes
    fac_nodes = ox.nearest_nodes(G,
                                 facilities.geometry.x.values,
                                 facilities.geometry.y.values)
    node_to_fid = {f_node: fid for f_node, fid in zip(fac_nodes, facilities["facility_id"])}
    unique_fac_nodes = set(fac_nodes)

    # Multi-source Dijkstra on reversed graph: computes distance from every node
    # to the nearest facility in a single search!
    print("     ... running multi-source network Dijkstra")
    try:
        G_rev = G.reverse(copy=False)
        dist_dict, path_dict = nx.multi_source_dijkstra(
            G_rev, sources=unique_fac_nodes, weight="length"
        )
    except Exception as exc:
        print(f"     ... multi-source Dijkstra fallback: {exc}")
        dist_dict, path_dict = {}, {}

    nearest_dists = []
    nearest_ids = []

    for idx, z_node in enumerate(zone_nodes):
        if z_node in dist_dict:
            best_dist = dist_dict[z_node]
            closest_f_node = path_dict[z_node][0]
            best_fid = node_to_fid.get(closest_f_node, facilities["facility_id"].iloc[0])
        else:
            # Fallback: Euclidean distance between centroid and all facilities
            eucl_dists = facilities.geometry.distance(centroids.iloc[idx])
            best_idx = eucl_dists.idxmin()
            best_dist = eucl_dists.loc[best_idx]
            best_fid = facilities.loc[best_idx, "facility_id"]

        nearest_dists.append(best_dist)
        nearest_ids.append(best_fid)

    zones = zones.copy()
    zones["nearest_facility_dist"] = nearest_dists
    zones["nearest_facility_id"] = nearest_ids

    print(f"[B3] Nearest facility -- "
          f"min={min(nearest_dists):.0f}m, "
          f"max={max(nearest_dists):.0f}m, "
          f"mean={np.mean(nearest_dists):.0f}m")

    return zones
