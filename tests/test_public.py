import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from main import app
from routers import public

ROW = {"lot_id": 66, "name": "양림동 공영주차장", "category": "공영", "fee_type": "유료",
       "address": "광주광역시 남구", "distance_m": 60, "total_spaces": 30, "disabled_spaces": 1,
       "disabled_free": 1, "general_occupancy": 0.9, "status": "여유", "lat": 35.1, "lon": 126.9}


class NearbyTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_nearby_passes_params_in_order(self):
        with patch("routers.public.fetch_all", return_value=[ROW]) as fetch:
            r = self.client.get("/api/parking/nearby", params={"lat": 35.1395, "lon": 126.9147})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()[0]["lot_id"], 66)
        self.assertEqual(fetch.call_args.args[1], (35.1395, 126.9147, 500, None, 30))

    def test_nearby_needs_no_login(self):
        with patch("routers.public.fetch_all", return_value=[]):
            r = self.client.get("/api/parking/nearby", params={"lat": 35.1, "lon": 126.9, "radius": 1000,
                                                              "at": "2026-12-24T18:00:00+09:00", "limit": 5})
        self.assertEqual(r.status_code, 200)

    def test_nearby_rejects_bad_input(self):
        self.assertEqual(self.client.get("/api/parking/nearby", params={"lat": 35.1}).status_code, 422)
        self.assertEqual(self.client.get("/api/parking/nearby", params={"lat": 35.1, "lon": 126.9, "radius": 5000}).status_code, 422)


class MountPublicTest(unittest.TestCase):
    def test_serves_index_when_dir_exists(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
                f.write("<!DOCTYPE html><title>대민</title>")
            test_app = FastAPI()
            with patch.dict(os.environ, {"PUBLIC_DIR": d}):
                public.mount_public(test_app)
            r = TestClient(test_app).get("/public/")
            self.assertEqual(r.status_code, 200)
            self.assertIn("대민", r.text)

    def test_skips_when_dir_missing(self):
        test_app = FastAPI()
        with patch.dict(os.environ, {"PUBLIC_DIR": "/nonexistent-dir"}):
            public.mount_public(test_app)
        self.assertEqual(TestClient(test_app).get("/public/").status_code, 404)


if __name__ == "__main__":
    unittest.main()
