"""② KPI, ③ 지도, ⑲ 데이터 기간 API 테스트.

DB 없이 돌아가도록 DB 응답을 흉내 낸다 (services.dashboard.fetch_one 을 바꿔치기).
실제 DB 값 확인은 Swagger 에서 한다.
"""

import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

from main import app
from schemas.auth import CurrentUser
from security import get_current_user
from test_api import request

KST = timezone(timedelta(hours=9))

KPI_ROW = {
    "festival_id": 11,
    "name": "제23회 광주 추억의 충장축제",
    "observed_at": datetime(2026, 10, 10, 18, 0, tzinfo=KST),
    "phase": "중",
    "lots": 176,
    "lots_with_data": 173,
    "disabled_capacity": 221,
    "disabled_occupied": 162,
    "disabled_free": 59,
    "disabled_demand": 250,
    "additional_needed": 29,
    "avg_general_occupancy": Decimal("1.000"),
    "violations_today": 71,
    "violations_unhandled": 17,
}

MAP_GEO = {
    "type": "FeatureCollection",
    "festival": {"festival_id": 11, "name": "제23회 광주 추억의 충장축제"},
    "observed_at": "2026-10-10T18:00:00+09:00",
    "radius_m": 1000,
    "features": [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [126.917051, 35.150168]},
            "properties": {"lot_id": 229, "name": "금남주차장", "status": "혼잡"},
        }
    ],
}

DATA_INFO_ROW = {
    "server_time": datetime(2026, 12, 17, 20, 41, tzinfo=KST),
    "occupancy_from": datetime(2026, 9, 1, tzinfo=KST),
    "occupancy_to": datetime(2027, 1, 31, 23, tzinfo=KST),
    "occupancy_rows": 3196632,
    "real_occupancy_last": None,
    "violations_total": 9040,
    "violations_ai": 11,
    "violations_officer": 0,
    "ai_violation_last": datetime(2026, 12, 24, 18, 58, tzinfo=KST),
    "festivals": 23,
    "parking_lots": 1762,
    "disabled_spaces": 1601,
}


class KpiTests(unittest.TestCase):
    """KPI 는 로그인이 필요하다. 로그인 검사는 test_auth 에서 따로 하고, 여기서는 로그인된 것으로 친다."""

    def setUp(self):
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(
            user_id=1, login_id="admin", name="관리자", role="admin")

    def tearDown(self):
        app.dependency_overrides.clear()

    def test_kpi_ok_and_params_passed(self):
        with patch("services.dashboard.fetch_one", return_value=KPI_ROW) as fake:
            status, body = request("/api/admin/festivals/11/kpi", "at=2026-10-10T18:00:00%2B09:00&radius=500")
        self.assertEqual(status, 200)
        self.assertEqual(body["additional_needed"], 29)
        self.assertEqual(body["avg_general_occupancy"], 1.0)
        self.assertEqual(body["observed_at"], "2026-10-10T18:00:00+09:00")
        festival_id, at, radius = fake.call_args.args[1]
        self.assertEqual((festival_id, radius), (11, 500))
        self.assertEqual(at, datetime(2026, 10, 10, 18, 0, tzinfo=KST))

    def test_kpi_without_at_uses_db_now(self):
        with patch("services.dashboard.fetch_one", return_value=KPI_ROW) as fake:
            status, _ = request("/api/admin/festivals/11/kpi")
        self.assertEqual(status, 200)
        self.assertEqual(fake.call_args.args[1], (11, None, 1000))
        self.assertIn("COALESCE", fake.call_args.args[0])

    def test_kpi_no_data_gives_nulls(self):
        row = {**KPI_ROW, "observed_at": None, "lots_with_data": 0, "disabled_capacity": None,
               "disabled_occupied": None, "disabled_free": None, "disabled_demand": None,
               "additional_needed": None, "avg_general_occupancy": None}
        with patch("services.dashboard.fetch_one", return_value=row):
            status, body = request("/api/admin/festivals/11/kpi")
        self.assertEqual(status, 200)
        self.assertIsNone(body["observed_at"])
        self.assertIsNone(body["additional_needed"])

    def test_kpi_unknown_festival_404(self):
        with patch("services.dashboard.fetch_one", return_value=None):
            status, body = request("/api/admin/festivals/9999/kpi")
        self.assertEqual(status, 404)
        self.assertEqual(body, {"detail": "축제를 찾을 수 없습니다."})

    def test_kpi_bad_params_422(self):
        for query in ("radius=0", "radius=2001", "at=not-a-time"):
            with self.subTest(query=query):
                status, _ = request("/api/admin/festivals/11/kpi", query)
                self.assertEqual(status, 422)


class MapTests(unittest.TestCase):
    def test_map_returns_geojson_as_is(self):
        with patch("services.dashboard.fetch_one", return_value={"geo": MAP_GEO}):
            status, body = request("/api/festivals/11/map", "radius=1000")
        self.assertEqual(status, 200)
        self.assertEqual(body, MAP_GEO)

    def test_map_unknown_festival_404(self):
        geo = {**MAP_GEO, "festival": None, "features": []}
        with patch("services.dashboard.fetch_one", return_value={"geo": geo}):
            status, _ = request("/api/festivals/9999/map")
        self.assertEqual(status, 404)


class DataInfoTests(unittest.TestCase):
    def test_data_info(self):
        with patch("services.dashboard.fetch_one", return_value=DATA_INFO_ROW):
            status, body = request("/api/data-info")
        self.assertEqual(status, 200)
        self.assertEqual(body["occupancy_from"], "2026-09-01T00:00:00+09:00")
        self.assertIsNone(body["real_occupancy_last"])
        self.assertEqual(body["festivals"], 23)


if __name__ == "__main__":
    unittest.main()
