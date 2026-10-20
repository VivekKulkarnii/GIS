"""
generate_demo_data.py
─────────────────────────────────────────────────────────
Generate an offline-capable, high-fidelity demo dataset for Bangalore
with 25 real ward names, realistic populations, geocoded facility points,
and an interconnected road network graph in UTM Zone 43N (EPSG:32643).

Ensures the entire platform runs instantly even if Overpass API is slow
or offline.
"""

import os
import numpy as np
import pandas as pd
import geopandas as gpd
import networkx as nx
from shapely.geometry import box, Point

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config

WARD_NAMES = [
    "Indiranagar", "Koramangala", "Whitefield", "Jayanagar", "Malleshwaram",
    "HSR Layout", "Electronic City", "Rajajinagar", "Hebbal", "Yelahanka",
    "BTM Layout", "Marathahalli", "Basavanagudi", "Shivajinagar", "Banashankari",
    "Ulsoor", "Frazer Town", "Yeshwanthpur", "Kengeri", "Bellandur",
    "Domlur", "Sadashivanagar", "Cooke Town", "Vijayanagar", "Peenya"
]

FACILITY_NAMES = {
    "healthcare": [
        "Manipal Hospital", "Apollo Hospital", "Fortis Hospital", "Narayana Health City",
        "Columbia Asia Hospital", "Bowring & Lady Curzon Hospital", "St. Philomena Hospital",
        "Victoria Hospital", "Aster CMI Hospital", "Sakra World Hospital",
        "Bapuji Maternity Home", "Chinmaya Mission Hospital", "Cloudnine Hospital",
        "Sparsh Hospital", "KIMS Hospital", "Mallya Hospital",
        "St. John's Medical College Hospital", "Bangalore Baptist Hospital",
        "Vydehi Institute of Medical Sciences", "Jayadeva Institute of Cardiology",
        "Nimhans Neuro Hospital", "Kidwai Memorial Oncology", "Command Hospital",
        "Agadi Hospital", "Sagar Hospital", "Santosh Hospital", "Apollo Clinic Indiranagar",
        "Manipal Clinic Koramangala", "Fortis Clinic Cunningham", "Medplus Health Hub",
        "Care Now Clinic", "Health & Glow Center", "Max Healthcare Clinic", "Prime Care Clinic",
        "Greenview Medical", "Motherhood Hospital", "Rainbow Children's Hospital",
        "Apollo Spectra", "Trustwell Hospital", "Pristyn Care Clinic"
    ],
    "education": [
        "National Public School", "Delhi Public School", "Bishop Cotton Boys' School",
        "St. Joseph's Boys' High School", "Bethany High School", "The Frank Anthony Public School",
        "Inventure Academy", "Greenwood High International", "TISB International School",
        "Mallya Aditi International", "Presidency School", "Kendriya Vidyalaya ASC",
        "Christ University", "IISc Bangalore", "PES University", "RV College of Engineering",
        "BMS College of Engineering", "MS Ramaiah Institute of Technology", "Bangalore University",
        "Mount Carmel College", "St. Joseph's University", "Jyoti Nivas College"
    ],
    "transport": [
        "Kempegowda Bus Station (Majestic)", "Shivajinagar Bus Station", "Shantinagar TTMC",
        "Domlur TTMC", "Koramangala Bus Depot", "Indiranagar Bus Stop", "Whitefield TTMC",
        "Yeshwanthpur TTMC", "Banashankari TTMC", "Jayanagar 4th Block Bus Stand",
        "Hebbal Bus Junction", "Kengeri Bus Terminal", "Electronic City Phase 1 Stop",
        "KR Puram Station Stop", "Cantonment Station Stop", "BTM Layout Bus Stop"
    ]
}


def generate_demo_dataset(facility_type: str = "healthcare") -> dict:
    """
    Generate synthetic, realistic Bangalore dataset.

    Returns dict with 'zones', 'facilities', 'graph'.
    """
    print("[Demo] Generating Bangalore synthetic GIS demo dataset ...")

    # Bangalore UTM Zone 43N approximate bounding box (5x5 grid = 25 wards)
    # Origin: ~ (765000, 1425000) to (795000, 1455000) (metres)
    min_x, min_y = 765000.0, 1425000.0
    cell_w, cell_h = 6000.0, 6000.0  # 6km x 6km per ward
    cols, rows = 5, 5

    zone_records = []
    rng = np.random.default_rng(42)

    for r in range(rows):
        for c in range(cols):
            idx = r * cols + c
            x0 = min_x + c * cell_w
            y0 = min_y + r * cell_h
            poly = box(x0, y0, x0 + cell_w, y0 + cell_h)
            name = WARD_NAMES[idx]
            # Urban center has higher population
            dist_from_center = np.hypot(c - 2, r - 2)
            pop = int(110000 / (1 + 0.3 * dist_from_center) + rng.normal(0, 5000))
            pop = max(pop, 25000)

            zone_records.append({
                "zone_id": f"Z{str(idx).zfill(4)}",
                "zone_name": name,
                "population": pop,
                "geometry": poly
            })

    zones = gpd.GeoDataFrame(zone_records, crs=config.DEFAULT_CRS)

    # ── Facilities ──────────────────────────────────────────
    names = FACILITY_NAMES.get(facility_type, FACILITY_NAMES["healthcare"])
    facility_records = []

    # Central bias probabilities for wards
    probs = np.array([
        (1.0 / (1 + 0.4 * np.hypot((idx % 5) - 2, (idx // 5) - 2)))
        for idx in range(len(zones))
    ])
    probs = probs / probs.sum()

    # Place facilities across the wards with some clustering in central wards
    for i, fname in enumerate(names):
        ward_idx = rng.choice(len(zones), p=probs)
        chosen_ward = zones.iloc[ward_idx]

        bounds = chosen_ward.geometry.bounds
        fx = rng.uniform(bounds[0] + 500, bounds[2] - 500)
        fy = rng.uniform(bounds[1] + 500, bounds[3] - 500)

        facility_records.append({
            "facility_id": f"F{str(i).zfill(5)}",
            "facility_type": facility_type,
            "name": fname,
            "geometry": Point(fx, fy)
        })

    facilities = gpd.GeoDataFrame(facility_records, crs=config.DEFAULT_CRS)

    # ── Road Network Graph ─────────────────────────────────
    G = nx.MultiDiGraph(crs=config.DEFAULT_CRS)
    G.graph["crs"] = config.DEFAULT_CRS

    # Create a dense road grid connecting centers and boundaries of wards
    node_id = 0
    grid_nodes = {}
    nx_steps, ny_steps = 11, 11
    gx = np.linspace(min_x + 1000, min_x + cols * cell_w - 1000, nx_steps)
    gy = np.linspace(min_y + 1000, min_y + rows * cell_h - 1000, ny_steps)

    for ix, x in enumerate(gx):
        for iy, y in enumerate(gy):
            grid_nodes[(ix, iy)] = node_id
            G.add_node(node_id, x=float(x), y=float(y))
            node_id += 1

    # Add bidirectional edges
    for ix in range(nx_steps):
        for iy in range(ny_steps):
            u = grid_nodes[(ix, iy)]
            # East
            if ix + 1 < nx_steps:
                v = grid_nodes[(ix + 1, iy)]
                length = float(gx[ix + 1] - gx[ix])
                G.add_edge(u, v, length=length, travel_time=length / 10.0)
                G.add_edge(v, u, length=length, travel_time=length / 10.0)
            # North
            if iy + 1 < ny_steps:
                v = grid_nodes[(ix, iy + 1)]
                length = float(gy[iy + 1] - gy[iy])
                G.add_edge(u, v, length=length, travel_time=length / 10.0)
                G.add_edge(v, u, length=length, travel_time=length / 10.0)

    # ── Spatial join & Derived columns ─────────────────────
    joined = gpd.sjoin(facilities, zones, how="inner", predicate="within")
    fac_counts = joined.groupby("zone_id").size().reset_index(name="num_facilities")
    zones = zones.merge(fac_counts, on="zone_id", how="left")
    zones["num_facilities"] = zones["num_facilities"].fillna(0).astype(int)

    zones["area_km2"] = zones.geometry.area / 1e6
    zones["population_density"] = zones["population"] / zones["area_km2"]
    zones["facility_per_capita"] = zones["num_facilities"] / zones["population"].replace(0, 1)

    # Save to data/raw for caching
    raw_boundaries = os.path.join(config.RAW_DATA_DIR, "boundaries")
    raw_facilities = os.path.join(config.RAW_DATA_DIR, "facilities")
    raw_pop = os.path.join(config.RAW_DATA_DIR, "population")

    os.makedirs(raw_boundaries, exist_ok=True)
    os.makedirs(raw_facilities, exist_ok=True)
    os.makedirs(raw_pop, exist_ok=True)

    zones.to_crs("EPSG:4326").to_file(os.path.join(raw_boundaries, "zones_grid.geojson"), driver="GeoJSON")
    facilities.to_crs("EPSG:4326").to_file(os.path.join(raw_facilities, f"{facility_type}.geojson"), driver="GeoJSON")
    zones[["zone_id", "population"]].to_csv(os.path.join(raw_pop, "synthetic_population.csv"), index=False)
    ox.save_graphml(G, os.path.join(config.PROCESSED_DATA_DIR, "road_network.graphml"))

    print(f"[Demo] Created {len(zones)} wards, {len(facilities)} facilities, and {G.number_of_nodes()} road nodes.")
    return {"zones": zones, "facilities": facilities, "graph": G}


import osmnx as ox
