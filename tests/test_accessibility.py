"""
test_accessibility.py
─────────────────────────────────────────────────────────
Unit tests for Branch 3 (Accessibility + Recommendation).
"""

import unittest
import numpy as np
import geopandas as gpd
import networkx as nx
from shapely.geometry import box, Point

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config
from branch3_accessibility.nearest_facility import compute_nearest_facility
from branch3_accessibility.accessibility_score import compute_accessibility
from branch3_accessibility.gap_analysis import compute_gap
from branch3_accessibility.priority_score import compute_priority
from branch3_accessibility.recommend_locations import recommend


class TestAccessibility(unittest.TestCase):
    def setUp(self):
        # 4 zones along a line
        geoms = [box(i * 1000, 0, (i + 1) * 1000, 1000) for i in range(4)]
        self.zones = gpd.GeoDataFrame({
            "zone_id": [f"Z{str(i).zfill(4)}" for i in range(4)],
            "zone_name": [f"Zone {i}" for i in range(4)],
            "population": [5000, 10000, 15000, 20000],
            "num_facilities": [1, 0, 0, 2],
            "predicted_demand": [100, 300, 500, 200],
            "geometry": geoms
        }, crs=config.DEFAULT_CRS)

        # 2 facilities
        self.facilities = gpd.GeoDataFrame({
            "facility_id": ["F00001", "F00002"],
            "facility_type": ["healthcare", "healthcare"],
            "name": ["Hospital A", "Hospital B"],
            "geometry": [Point(500, 500), Point(3500, 500)]
        }, crs=config.DEFAULT_CRS)

        # Simple road network graph connecting the centroids
        self.G = nx.MultiDiGraph(crs=config.DEFAULT_CRS)
        self.G.graph["crs"] = config.DEFAULT_CRS
        # Add nodes with coordinates
        coords = {
            1: (500, 500),
            2: (1500, 500),
            3: (2500, 500),
            4: (3500, 500),
            # Intersection nodes with degree >= 3 for recommendations
            5: (1500, 400),
            6: (1500, 600),
            7: (2500, 400),
            8: (2500, 600)
        }
        for n, (x, y) in coords.items():
            self.G.add_node(n, x=x, y=y)

        # Edges along main road
        for u, v in [(1, 2), (2, 3), (3, 4), (2, 1), (3, 2), (4, 3)]:
            self.G.add_edge(u, v, length=1000.0, travel_time=60.0)

        # Side road edges at node 2 and node 3 to give degree >= 3
        for u, v in [(2, 5), (5, 2), (2, 6), (6, 2), (3, 7), (7, 3), (3, 8), (8, 3)]:
            self.G.add_edge(u, v, length=100.0, travel_time=10.0)

    def test_nearest_facility_computation(self):
        """Test nearest facility network distance computation."""
        zones = compute_nearest_facility(self.zones, self.facilities, self.G)
        self.assertIn("nearest_facility_dist", zones.columns)
        self.assertIn("nearest_facility_id", zones.columns)
        # Zone 0 contains facility F00001 at its center
        self.assertAlmostEqual(zones.loc[0, "nearest_facility_dist"], 0.0, delta=50.0)
        # Zone 1 should be ~1000m away from facility F00001
        self.assertGreater(zones.loc[1, "nearest_facility_dist"], 500.0)

    def test_accessibility_score(self):
        """Test accessibility score calculation."""
        zones = compute_nearest_facility(self.zones, self.facilities, self.G)
        zones = compute_accessibility(zones)
        self.assertIn("accessibility", zones.columns)
        self.assertTrue((zones["accessibility"] >= 0.0).all())
        self.assertTrue((zones["accessibility"] <= 1.0).all())
        # Zone with 0 distance should have accessibility 1.0
        self.assertAlmostEqual(zones.loc[0, "accessibility"], 1.0, places=2)

    def test_gap_analysis(self):
        """Test infrastructure gap calculation."""
        zones = compute_gap(self.zones)
        self.assertIn("infrastructure_gap", zones.columns)
        self.assertTrue((zones["infrastructure_gap"] >= 0.0).all())

    def test_priority_score(self):
        """Test MCDA priority score and ranking."""
        zones = compute_nearest_facility(self.zones, self.facilities, self.G)
        zones = compute_accessibility(zones)
        zones = compute_gap(zones)
        zones = compute_priority(zones)
        self.assertIn("priority_score", zones.columns)
        self.assertIn("priority_rank", zones.columns)
        self.assertEqual(zones["priority_rank"].min(), 1)
        self.assertEqual(len(zones["priority_rank"]), len(self.zones))

    def test_recommend_locations(self):
        """Test candidate site generation for new facilities."""
        zones = compute_nearest_facility(self.zones, self.facilities, self.G)
        zones = compute_accessibility(zones)
        zones = compute_gap(zones)
        zones = compute_priority(zones)

        recs = recommend(zones, self.facilities, self.G, top_n=2, top_k=2)
        self.assertIn("rec_id", recs.columns)
        self.assertIn("zone_id", recs.columns)
        self.assertIn("geometry", recs.columns)
        self.assertTrue(len(recs) > 0)


if __name__ == "__main__":
    unittest.main()
