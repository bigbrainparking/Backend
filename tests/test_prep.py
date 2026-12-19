"""㉖ 체크리스트, ㉗ 지난 회차, ㉕ 장비 테스트 (DB 응답 흉내)."""

import os
import unittest
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

import psycopg

os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret-1234")

from test_auth import call  # noqa: E402
from test_violations import token  # noqa: E402

KST = timezone(timedelta(hours=9))
EXISTS = {"ok": 1}

CHECK_ROWS = [{"item_no": i, "label": f"항목{i}", "checked": i == 1, "checked_by": 2 if i == 1 else None,
               "checked_by_name": "테스트" if i == 1 else None,
               "checked_at": datetime(2026, 12, 20, 10, 0, tzinfo=KST) if i == 1 else None} for i in range(1, 7)]
PAST_ROW = {"lot_id": 86, "name": "사직동 공영주차장", "distance_m": 410, "disabled_spaces": 3, "past_count": 23,
            "past_start": date(2025, 12, 1), "past_end": date(2025, 12, 31), "is_dummy": True}
DEVICE_ROW = {"device_id": "CAM-0066", "device_type": "AI 카메라", "installed_on": date(2026, 11, 1), "is_real": True,
              "memo": None, "lot_id": 66, "lot_name": "양림동 공영주차장", "district": "남구", "distance_m": 166,
              "status": "ok", "last_received_at": datetime(2026, 12, 24, 18, 0, tzinfo=KST),
              "hourly_statuses": ["ok", "ok", "warn", "ok", "ok", "ok"], "lat": 35.137, "lon": 126.915}


class ChecklistTests(unittest.TestCase):
    def test_get(self):
        with patch("services.festival_ops.fetch_one", return_value=EXISTS), \
             patch("services.prep.fetch_all", return_value=CHECK_ROWS):
            code, body = call("GET", "/api/admin/festivals/23/checklist", token=token("viewer"))
        self.assertEqual(code, 200)
        self.assertEqual(len(body), 6)
        self.assertTrue(body[0]["checked"])

    def test_get_unknown_festival_404(self):
        with patch("services.festival_ops.fetch_one", return_value=None):
            code, _ = call("GET", "/api/admin/festivals/9999/checklist", token=token())
        self.assertEqual(code, 404)

    def test_set_uses_token_user(self):
        row = {"item_no": 2, "checked": True, "checked_by": 2, "checked_at": datetime(2026, 12, 20, tzinfo=KST)}
        with patch("services.prep.fetch_one", return_value=row) as fake:
            code, body = call("PUT", "/api/admin/festivals/23/checklist/2", {"checked": True}, token("officer", 2))
        self.assertEqual(code, 200)
        self.assertEqual(fake.call_args.args[1], (23, 2, True, 2))
        self.assertEqual(body["checked_by"], 2)

    def test_set_viewer_403_and_bad_item_400_and_unknown_404(self):
        self.assertEqual(call("PUT", "/api/admin/festivals/23/checklist/2", {"checked": True}, token("viewer"))[0], 403)
        with patch("services.prep.fetch_one", side_effect=psycopg.errors.ForeignKeyViolation("item")):
            self.assertEqual(call("PUT", "/api/admin/festivals/23/checklist/9", {"checked": True}, token())[0], 400)
        with patch("services.prep.fetch_one", return_value=None):
            self.assertEqual(call("PUT", "/api/admin/festivals/9999/checklist/1", {"checked": True}, token())[0], 404)

    def test_set_needs_body(self):
        self.assertEqual(call("PUT", "/api/admin/festivals/23/checklist/1", {}, token())[0], 422)


class PastCountTests(unittest.TestCase):
    def test_ok_default_radius_500(self):
        with patch("services.festival_ops.fetch_one", return_value=EXISTS), \
             patch("services.prep.fetch_all", return_value=[PAST_ROW]) as fake:
            code, body = call("GET", "/api/admin/festivals/23/past-counts", token=token())
        self.assertEqual(code, 200)
        self.assertEqual(body[0]["past_count"], 23)
        self.assertEqual(fake.call_args.args[1], (23, 500))

    def test_unknown_festival_404(self):
        with patch("services.festival_ops.fetch_one", return_value=None):
            self.assertEqual(call("GET", "/api/admin/festivals/9999/past-counts", token=token())[0], 404)


class DeviceTests(unittest.TestCase):
    def test_list(self):
        with patch("services.prep.fetch_all", return_value=[DEVICE_ROW]) as fake:
            code, body = call("GET", "/api/admin/devices?festivalId=23&at=2026-12-24T18:00:00%2B09:00",
                              token=token())
        self.assertEqual(code, 200)
        self.assertTrue(body[0]["is_real"])
        self.assertEqual(fake.call_args.args[1], (23, datetime(2026, 12, 24, 18, 0, tzinfo=KST), 500, None))

    def test_list_all(self):
        with patch("services.prep.fetch_all", return_value=[]) as fake:
            call("GET", "/api/admin/devices", token=token())
        self.assertEqual(fake.call_args.args[1], (None, None, 500, None))

    def test_detail_and_404(self):
        with patch("services.prep.fetch_one", return_value=DEVICE_ROW) as fake:
            code, body = call("GET", "/api/admin/devices/CAM-0066", token=token())
        self.assertEqual((code, body["device_id"]), (200, "CAM-0066"))
        self.assertEqual(fake.call_args.args[1], (None, None, 500, "CAM-0066"))
        with patch("services.prep.fetch_one", return_value=None):
            self.assertEqual(call("GET", "/api/admin/devices/NOPE", token=token())[0], 404)

    def test_needs_login(self):
        self.assertEqual(call("GET", "/api/admin/devices")[0], 401)


if __name__ == "__main__":
    unittest.main()
