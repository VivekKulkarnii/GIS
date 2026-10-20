"""
test_gis.py
─────────────────────────────────────────────────────────
Unit tests for Branch 1 (Data + GIS).
"""

import unittest
import numpy as np
import geopandas as gpd
from shapely.geometry import box, Point

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config
from branch1_data_gis.fetch_boundaries import _create_grid_zones
from branch1_data_gis.fetch_population import _generate_synthetic_population, load_population


class TestGIS(unittest.TestCase):
    def setUp(self):
        # Create a simple synthetic boundary: 4km x 4km square in UTM
        self.boundary = gpd.GeoDataFrame(
            geometry=[box(0, 0, 4000, 4000)],
            crs=config.DEFAULT_CRS
        )

    def test_grid_generation(self):
        """Test generating grid zones from boundary."""
        zones = _create_grid_zones(self.boundary, cell_size_m=2000)
        # 4km x 4km with 2km cells should produce exactly 4 zones
        self.assertEqual(len(zones), 4)
        self.assertIn("zone_id", zones.columns)
        self.assertIn("zone_name", zones.columns)
        self.assertIn("geometry", zones.columns)

    def test_synthetic_population(self):
        """Test synthetic population generation."""
        zones = _create_grid_zones(self.boundary, cell_size_m=2000)
        pop = _generate_synthetic_population(zones, base_density=10000, seed=42)
        self.assertEqual(len(pop), len(zones))
        self.assertTrue((pop >= 100).all())

    def test_load_population_attaches_column(self):
        """Test load_population attaches population column to zones."""
        zones = _create_grid_zones(self.boundary, cell_size_m=2000)
        zones = load_population(zones)
        self.assertIn("population", zones.columns)
        self.assertTrue(zones["population"].sum() > 0)


if __name__ == "__main__":
    unittest.main()
