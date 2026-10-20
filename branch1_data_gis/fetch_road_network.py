"""
fetch_road_network.py
─────────────────────────────────────────────────────────
Download the street / road network for the target city from
OpenStreetMap using OSMnx and augment it with travel-time
edge attributes.

The resulting NetworkX MultiDiGraph is cached as a GraphML file
so subsequent runs skip the download.
"""

import os
import osmnx as ox
import networkx as nx

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config


def load_road_network(city: str = None,
                      network_type: str = None) -> nx.MultiDiGraph:
    """
    Load (or download + cache) the street network for *city*.

    The graph is:
      • projected to the config CRS (metres)
      • augmented with ``speed_kph`` and ``travel_time`` edge attrs

    Parameters
    ----------
    city : str
        OSMnx-compatible place name.
    network_type : str
        One of 'drive', 'walk', 'bike', 'all'.

    Returns
    -------
    nx.MultiDiGraph — projected, with travel-time attributes.
    """
    city = city or config.DEFAULT_CITY
    network_type = network_type or config.NETWORK_TYPE

    cache_path = os.path.join(config.PROCESSED_DATA_DIR, "road_network.graphml")

    # ── Try cache ───────────────────────────────────────────
    if os.path.exists(cache_path):
        print(f"[B1] Loading cached road network: {cache_path}")
        G = ox.load_graphml(cache_path)
        return G

    # ── Download ────────────────────────────────────────────
    print(f"[B1] Downloading {network_type} network for '{city}' via OSMnx ...")
    G = ox.graph_from_place(city, network_type=network_type)

    # Project to metric CRS
    G = ox.project_graph(G, to_crs=config.DEFAULT_CRS)

    # Add travel-time attributes
    G = ox.add_edge_speeds(G)
    G = ox.add_edge_travel_times(G)

    # Cache
    ox.save_graphml(G, cache_path)
    print(f"[B1] Cached road network ({G.number_of_nodes()} nodes, "
          f"{G.number_of_edges()} edges) -> {cache_path}")

    return G


# ── CLI helper ──────────────────────────────────────────────
if __name__ == "__main__":
    G = load_road_network()
    print(f"Nodes: {G.number_of_nodes()}, Edges: {G.number_of_edges()}")
