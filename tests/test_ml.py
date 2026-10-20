"""
test_ml.py
─────────────────────────────────────────────────────────
Unit tests for Branch 2 (Machine Learning Demand Prediction).
"""

import unittest
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import box

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config
from branch2_ml_demand.feature_engineering import build_features
from branch2_ml_demand.generate_historical import generate_demand
from branch2_ml_demand.train_model import train_and_save
from branch2_ml_demand.predict_demand import predict


class TestML(unittest.TestCase):
    def setUp(self):
        # 10 mock zones
        geoms = [box(i * 1000, 0, (i + 1) * 1000, 1000) for i in range(10)]
        self.zones = gpd.GeoDataFrame({
            "zone_id": [f"Z{str(i).zfill(4)}" for i in range(10)],
            "zone_name": [f"Zone {i}" for i in range(10)],
            "population": [5000 + i * 1000 for i in range(10)],
            "area_km2": [1.0 for _ in range(10)],
            "population_density": [5000.0 + i * 1000.0 for i in range(10)],
            "num_facilities": [i % 3 for i in range(10)],
            "facility_per_capita": [(i % 3) / (5000 + i * 1000) for i in range(10)],
            "geometry": geoms
        }, crs=config.DEFAULT_CRS)

    def test_demand_generation(self):
        """Test synthetic historical demand generation."""
        zones_with_demand = generate_demand(self.zones, seed=42)
        self.assertIn("demand", zones_with_demand.columns)
        self.assertTrue((zones_with_demand["demand"] >= 0).all())

    def test_feature_engineering(self):
        """Test feature matrix construction."""
        features = build_features(self.zones)
        self.assertEqual(len(features), 10)
        self.assertIn("population", features.columns)
        self.assertIn("num_facilities", features.columns)
        self.assertFalse(features.isna().any().any())

    def test_train_and_predict(self):
        """Test training ML models and generating predictions."""
        zones_with_demand = generate_demand(self.zones, seed=42)
        features = build_features(zones_with_demand)
        target = zones_with_demand.set_index("zone_id")["demand"]

        result = train_and_save(features, target, test_size=0.3, seed=42)
        self.assertIn("model", result)
        self.assertIn("metrics", result)

        predicted_zones = predict(self.zones)
        self.assertIn("predicted_demand", predicted_zones.columns)
        self.assertEqual(len(predicted_zones), len(self.zones))
        self.assertTrue((predicted_zones["predicted_demand"] >= 0).all())


if __name__ == "__main__":
    unittest.main()
