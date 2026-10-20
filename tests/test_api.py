"""
test_api.py
─────────────────────────────────────────────────────────
Unit tests for Branch 4 (Backend Flask REST API).
"""

import unittest
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config
from branch4_backend_frontend.app import create_app


class TestAPI(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    def test_dashboard_index(self):
        """Test landing page renders."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Urban Infrastructure Planner", response.data)

    def test_about_page(self):
        """Test about/methodology page renders."""
        response = self.client.get("/about")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"About This Platform", response.data)

    def test_stats_endpoint(self):
        """Test stats endpoint returns JSON object."""
        response = self.client.get("/api/stats")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIsInstance(data, dict)

    def test_analyze_endpoint_validation(self):
        """Test re-analyze endpoint with custom weights."""
        zones_path = os.path.join(config.PROCESSED_DATA_DIR, "zones.geojson")
        payload = {"demand": 0.5, "gap": 0.3, "accessibility": 0.2}

        response = self.client.post(
            "/api/analyze",
            data=json.dumps(payload),
            content_type="application/json"
        )
        if os.path.exists(zones_path):
            self.assertEqual(response.status_code, 200)
            data = response.get_json()
            self.assertEqual(data.get("type"), "FeatureCollection")
        else:
            # If pipeline hasn't been run yet, returns 404 message
            self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
