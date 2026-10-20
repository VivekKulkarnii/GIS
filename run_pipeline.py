"""
run_pipeline.py
═══════════════════════════════════════════════════════════
End-to-end pipeline that runs all 4 branches in sequence:

    Branch 1 -> Data + GIS preprocessing
    Branch 2 -> ML demand prediction
    Branch 3 -> Accessibility + Recommendation
    Branch 4 -> (prints instructions to start the Flask server)

Usage:
    python run_pipeline.py
    python run_pipeline.py --demo
    python run_pipeline.py --city "Bangalore, India" --facility healthcare
"""

import argparse
import sys
import os
import time

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config


def run(city: str = None, facility_type: str = "healthcare", demo: bool = False):
    """Execute the full pipeline."""
    city = city or config.DEFAULT_CITY
    start = time.time()

    print("=" * 60)
    print("  Urban Infrastructure Planning Platform -- Pipeline")
    print(f"  City: {city}")
    print(f"  Facility type: {facility_type}")
    print(f"  Mode: {'Demo dataset' if demo else 'Live / Cached GIS'}")
    print("=" * 60)

    # ── Branch 1 — Data + GIS ───────────────────────────
    print("\n\n" + "=" * 60)
    print("  BRANCH 1 -- DATA + GIS")
    print("=" * 60)

    if demo:
        from branch1_data_gis.generate_demo_data import generate_demo_dataset
        b1 = generate_demo_dataset(facility_type=facility_type)
    else:
        try:
            from branch1_data_gis.gis_preprocessing import run_preprocessing
            b1 = run_preprocessing(city=city, facility_type=facility_type)
        except Exception as exc:
            print(f"[Pipeline] Live OSM fetch failed or timed out ({exc}).")
            print("[Pipeline] Falling back to high-fidelity demo dataset ...")
            from branch1_data_gis.generate_demo_data import generate_demo_dataset
            b1 = generate_demo_dataset(facility_type=facility_type)

    zones = b1["zones"]
    facilities = b1["facilities"]
    G = b1["graph"]

    # ── Branch 2 — ML Demand ────────────────────────────
    print("\n\n" + "=" * 60)
    print("  BRANCH 2 -- ML DEMAND PREDICTION")
    print("=" * 60)

    from branch2_ml_demand.generate_historical import generate_demand
    from branch2_ml_demand.feature_engineering import build_features
    from branch2_ml_demand.train_model import train_and_save
    from branch2_ml_demand.predict_demand import predict

    zones = generate_demand(zones)
    features = build_features(zones)
    target = zones.set_index("zone_id")["demand"]
    train_and_save(features, target)
    zones = predict(zones)

    # ── Branch 3 — Accessibility + Recommendation ──────
    print("\n\n" + "=" * 60)
    print("  BRANCH 3 -- ACCESSIBILITY + RECOMMENDATION")
    print("=" * 60)

    from branch3_accessibility.nearest_facility import compute_nearest_facility
    from branch3_accessibility.accessibility_score import compute_accessibility
    from branch3_accessibility.gap_analysis import compute_gap
    from branch3_accessibility.priority_score import compute_priority
    from branch3_accessibility.recommend_locations import recommend

    zones = compute_nearest_facility(zones, facilities, G)
    zones = compute_accessibility(zones)
    zones = compute_gap(zones)
    zones = compute_priority(zones)
    recommendations = recommend(zones, facilities, G)

    # ── Save final zones ────────────────────────────────
    out_path = os.path.join(config.PROCESSED_DATA_DIR, "zones.geojson")
    zones.to_crs("EPSG:4326").to_file(out_path, driver="GeoJSON")
    print(f"\n[Pipeline] Final zones saved -> {out_path}")

    elapsed = time.time() - start
    print("\n\n" + "=" * 60)
    print(f"  PIPELINE COMPLETE -- {elapsed:.1f}s")
    print(f"  Zones: {len(zones)}  |  Facilities: {len(facilities)}"
          f"  |  Recommendations: {len(recommendations)}")
    print("=" * 60)

    # ── Branch 4 instructions ───────────────────────────
    print("\n  To start the dashboard:")
    print("    python -m branch4_backend_frontend.app")
    print("    -> http://127.0.0.1:5000\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run the Urban Infrastructure Planning pipeline."
    )
    parser.add_argument("--city", type=str, default=None,
                        help="City name (OSMnx-compatible)")
    parser.add_argument("--facility", type=str, default="healthcare",
                        choices=list(config.FACILITY_TYPES.keys()),
                        help="Facility type to analyse")
    parser.add_argument("--demo", action="store_true",
                        help="Run instantly with high-fidelity demo dataset")
    args = parser.parse_args()
    run(city=args.city, facility_type=args.facility, demo=args.demo)
