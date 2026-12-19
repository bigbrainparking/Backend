"""⑳ 관리 구역, ㉑ 위반 의심 목록, ⑦ 추가 필요 면수 테스트 (DB 응답 흉내)."""

import os
import unittest
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret-1234")

from test_auth import call  # noqa: E402
from test_violations import token  # noqa: E402

KST = timezone(timedelta(hours=9))
EXISTS = {"ok": 1}

ZONE_ROW = {
    "lot_id": 66, "name": "양림동 공영주차장", "category": "공영", "district": "남구", "distance_m": 166,
    "disabled_spaces": 1, "disabled_estimated": False, "disabled_occupied": 1, "disabled_free": 0,
    "disabled_demand": 2, "additional_needed": 1, "status": "부족",
    "observed_at": datetime(2026, 12, 24, 18, 0, tzinfo=KST), "violations_today": 3, "unconfirmed": 1,
    "in_progress": 1, "recent_30min": True, "priority": 6, "devices": 2, "devices_issue": 0,
    "lat": 35.137, "lon": 126.915,
}

DETECTION_ROW = {
    "violation_id": 9030, "number": 12, "detected_at": datetime(2026, 12, 24, 17, 58, tzinfo=KST),
    "detected_time": "17:58", "lot_id": 66, "lot_name": "양림동 공영주차장", "slot_no": 1, "device_id": "CAM-066-1",
    "violation_type": "무표지주차", "confidence": 93, "status": "미처리", "plate_number": "12가3456",
    "detected_by": "ai", "image_path": None, "video_path": None, "ended_at": None, "ongoing": True,
    "duration_min": 2, "handled_at": None, "handle_memo": None,
}

DAY_ROW = {"day": date(2026, 12, 24), "peak_hour": 18, "lots": 17, "capacity": 20, "peak_demand": 26,
           "additional_needed": 6}
LOT_ROW = {"lot_id": 66, "name": "양림동 공영주차장", "category": "공영", "distance_m": 166, "disabled_spaces": 1,
           "disabled_estimated": False, "peak_demand": 3, "additional_needed": 2, "short_hours": 40,
           "peak_at": datetime(2026, 12, 24, 18, 0, tzinfo=KST), "lat": 35.137, "lon": 126.915}


class ZoneTests(unittest.TestCase):
    def test_ok_with_params(self):
        with patch("services.festival_ops.fetch_one", return_value=EXISTS), \
             patch("services.festival_ops.fetch_all", return_value=[ZONE_ROW]) as fake:
            code, body = call("GET", "/api/admin/festivals/23/zones?at=2026-12-24T18:00:00%2B09:00",
                              token=token("viewer"))
        self.assertEqual(code, 200)
        self.assertEqual(body[0]["status"], "부족")
        self.assertIn("api_festival_zones", fake.call_args.args[0])
        self.assertEqual(fake.call_args.args[1], (23, datetime(2026, 12, 24, 18, 0, tzinfo=KST), 500))

    def test_outer_festival_empty_list(self):
        with patch("services.festival_ops.fetch_one", return_value=EXISTS), \
             patch("services.festival_ops.fetch_all", return_value=[]):
            code, body = call("GET", "/api/admin/festivals/1/zones", token=token())
        self.assertEqual((code, body), (200, []))

    def test_unknown_festival_404(self):
        with patch("services.festival_ops.fetch_one", return_value=None), \
             patch("services.festival_ops.fetch_all") as fake:
            code, _ = call("GET", "/api/admin/festivals/9999/zones", token=token())
        self.assertEqual(code, 404)
        fake.assert_not_called()

    def test_needs_login_and_radius_limits(self):
        self.assertEqual(call("GET", "/api/admin/festivals/23/zones")[0], 401)
        self.assertEqual(call("GET", "/api/admin/festivals/23/zones?radius=2001", token=token())[0], 422)


class DetectionTests(unittest.TestCase):
    def test_ok_with_day(self):
        with patch("services.festival_ops.fetch_one", return_value=EXISTS), \
             patch("services.festival_ops.fetch_all", return_value=[DETECTION_ROW]) as fake:
            code, body = call("GET", "/api/admin/festivals/23/detections?day=2026-12-24"
                                     "&at=2026-12-24T18:00:00%2B09:00&radius=500", token=token())
        self.assertEqual(code, 200)
        self.assertEqual(body[0]["number"], 12)
        self.assertEqual(body[0]["confidence"], 93)
        at = datetime(2026, 12, 24, 18, 0, tzinfo=KST)
        self.assertEqual(fake.call_args.args[1], (23, date(2026, 12, 24), at, at, 500))

    def test_day_omitted_uses_at_date_in_sql(self):
        with patch("services.festival_ops.fetch_one", return_value=EXISTS), \
             patch("services.festival_ops.fetch_all", return_value=[]) as fake:
            code, _ = call("GET", "/api/admin/festivals/23/detections", token=token())
        self.assertEqual(code, 200)
        self.assertEqual(fake.call_args.args[1], (23, None, None, None, 500))
        self.assertIn("Asia/Seoul", fake.call_args.args[0])

    def test_unknown_festival_404(self):
        with patch("services.festival_ops.fetch_one", return_value=None):
            code, _ = call("GET", "/api/admin/festivals/9999/detections", token=token())
        self.assertEqual(code, 404)


class ShortageTests(unittest.TestCase):
    def test_combines_two_functions(self):
        with patch("services.festival_ops.fetch_one", return_value=EXISTS), \
             patch("services.festival_ops.fetch_all", side_effect=[[DAY_ROW], [LOT_ROW]]) as fake:
            code, body = call("GET", "/api/admin/festivals/23/shortage?radius=500", token=token())
        self.assertEqual(code, 200)
        self.assertEqual(body["total_by_day"][0]["additional_needed"], 6)
        self.assertEqual(body["lots"][0]["short_hours"], 40)
        queries = [c.args[0] for c in fake.call_args_list]
        self.assertIn("festival_shortage", queries[0])
        self.assertIn("api_festival_shortage_lots", queries[1])
        self.assertEqual(fake.call_args_list[1].args[1], (23, 500))

    def test_unknown_festival_404(self):
        with patch("services.festival_ops.fetch_one", return_value=None):
            code, _ = call("GET", "/api/admin/festivals/9999/shortage", token=token())
        self.assertEqual(code, 404)


if __name__ == "__main__":
    unittest.main()
