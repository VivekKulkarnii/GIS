"""
config.py — Central configuration for the Urban Infrastructure Planning Platform.

All branches import settings from here. Adjust these values
to change the target city, CRS, analysis parameters, or file paths.
"""

import os

# ─── City / Area Settings ───────────────────────────────────────────
DEFAULT_CITY = "Bangalore, India"
DEFAULT_CRS = "EPSG:32643"           # UTM Zone 43N (covers Bangalore)
NETWORK_TYPE = "drive"                # 'drive', 'walk', 'bike', 'all'

# ─── Facility Type Definitions ──────────────────────────────────────
FACILITY_TYPES = {
    "healthcare": {
        "label": "Healthcare",
        "osm_tags": {"amenity": ["hospital", "clinic", "doctors", "pharmacy"]},
        "icon": "🏥",
        "color": "#e74c3c",
    },
    "education": {
        "label": "Education",
        "osm_tags": {"amenity": ["school", "college", "university", "kindergarten"]},
        "icon": "🏫",
        "color": "#3498db",
    },
    "transport": {
        "label": "Public Transport",
        "osm_tags": {"amenity": "bus_station", "highway": "bus_stop", "railway": "station"},
        "icon": "🚏",
        "color": "#2ecc71",
    },
}

# ─── Priority Score Weights (must sum to 1.0) ──────────────────────
DEFAULT_WEIGHTS = {
    "demand": 0.40,
    "gap": 0.35,
    "accessibility": 0.25,
}

# ─── Analysis Parameters ───────────────────────────────────────────
TOP_N_PRIORITY_ZONES = 10            # High-priority zones to surface
TOP_K_CANDIDATES = 5                 # Candidate locations per priority zone
TRAVEL_TIME_THRESHOLD = 900          # 15 minutes (seconds)
DISTANCE_THRESHOLD_KM = 5.0         # Max acceptable distance to nearest facility

# ─── Paths ──────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

RAW_DATA_DIR = os.path.join(BASE_DIR, "data", "raw")
PROCESSED_DATA_DIR = os.path.join(BASE_DIR, "data", "processed")
MODEL_DIR = os.path.join(BASE_DIR, "data", "models")

# Ensure directories exist at import time
for _dir in [RAW_DATA_DIR, PROCESSED_DATA_DIR, MODEL_DIR]:
    os.makedirs(_dir, exist_ok=True)
