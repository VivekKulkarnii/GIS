"""
api.py — REST API endpoints returning GeoJSON / JSON.
─────────────────────────────────────────────────────────
All heavy computation (GIS, ML, accessibility) happens in the
pipeline modules.  This layer just loads processed files and
optionally re-runs analysis with custom weights.
"""

import os
import json
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from flask import Blueprint, jsonify, request
import geopandas as gpd

import config

api_bp = Blueprint("api", __name__)


def _load_geojson(filename: str) -> dict:
    """Load a processed GeoJSON file and return as Python dict."""
    path = os.path.join(config.PROCESSED_DATA_DIR, filename)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ─── Zones ──────────────────────────────────────────────────
@api_bp.route("/zones")
def get_zones():
    """Return all zones with population, demand, accessibility, priority."""
    data = _load_geojson("zones.geojson")
    if data is None:
        return jsonify({"error": "zones.geojson not found. Run the pipeline first."}), 404
    return jsonify(data)


# ─── Facilities ─────────────────────────────────────────────
@api_bp.route("/facilities")
@api_bp.route("/facilities/<facility_type>")
def get_facilities(facility_type=None):
    """Return facility points, optionally filtered by type."""
    data = _load_geojson("facilities.geojson")
    if data is None:
        return jsonify({"error": "facilities.geojson not found."}), 404

    if facility_type:
        data["features"] = [
            f for f in data["features"]
            if f.get("properties", {}).get("facility_type") == facility_type
        ]
    return jsonify(data)


# ─── Recommendations ────────────────────────────────────────
@api_bp.route("/recommendations")
def get_recommendations():
    """Return recommended new facility locations."""
    data = _load_geojson("recommendations.geojson")
    if data is None:
        return jsonify({"error": "recommendations.geojson not found."}), 404
    return jsonify(data)


# ─── Summary Statistics ─────────────────────────────────────
@api_bp.route("/stats")
def get_stats():
    """Return high-level summary statistics."""
    zones_path = os.path.join(config.PROCESSED_DATA_DIR, "zones.geojson")
    fac_path = os.path.join(config.PROCESSED_DATA_DIR, "facilities.geojson")
    rec_path = os.path.join(config.PROCESSED_DATA_DIR, "recommendations.geojson")

    stats = {}

    if os.path.exists(zones_path):
        gdf = gpd.read_file(zones_path)
        stats["total_zones"] = len(gdf)
        if "population" in gdf.columns:
            stats["total_population"] = int(gdf["population"].sum())
        if "accessibility" in gdf.columns:
            stats["avg_accessibility"] = round(float(gdf["accessibility"].mean()), 3)
        if "priority_score" in gdf.columns:
            stats["avg_priority"] = round(float(gdf["priority_score"].mean()), 3)
            stats["max_priority"] = round(float(gdf["priority_score"].max()), 3)
        if "predicted_demand" in gdf.columns:
            stats["total_demand"] = int(gdf["predicted_demand"].sum())

    if os.path.exists(fac_path):
        fac = gpd.read_file(fac_path)
        stats["total_facilities"] = len(fac)

    if os.path.exists(rec_path):
        rec = gpd.read_file(rec_path)
        stats["total_recommendations"] = len(rec)

    return jsonify(stats)


# ─── Re-analyse with custom weights ─────────────────────────
@api_bp.route("/analyze", methods=["POST"])
def analyze():
    """
    Re-compute priority scores with custom weights.

    POST JSON body:
        { "demand": 0.4, "gap": 0.35, "accessibility": 0.25 }
    """
    zones_path = os.path.join(config.PROCESSED_DATA_DIR, "zones.geojson")
    if not os.path.exists(zones_path):
        return jsonify({"error": "Run the pipeline first."}), 404

    weights = request.get_json(force=True)
    w_d = float(weights.get("demand", 0.4))
    w_g = float(weights.get("gap", 0.35))
    w_a = float(weights.get("accessibility", 0.25))

    gdf = gpd.read_file(zones_path)

    # Re-import priority computation
    from branch3_accessibility.priority_score import compute_priority

    gdf = gdf.to_crs(config.DEFAULT_CRS)
    gdf = compute_priority(gdf, weights={"demand": w_d, "gap": w_g,
                                         "accessibility": w_a})

    # Save updated zones
    gdf.to_crs("EPSG:4326").to_file(zones_path, driver="GeoJSON")

    with open(zones_path, "r", encoding="utf-8") as f:
        return jsonify(json.load(f))
