"""⑨ 위반 목록, ⑪ 위반 처리, ⑪-2 상세, ㉒ 처리 기록·메모 테스트.

DB 없이 돌아가도록 services.violations 의 fetch_one / fetch_all 을 바꿔치기한다.
로그인은 실제 토큰을 만들어 붙인다 (role 별 권한 확인).
"""

import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import psycopg

os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret-1234")

from schemas.auth import CurrentUser  # noqa: E402
from security import create_access_token  # noqa: E402
from test_auth import call  # noqa: E402

KST = timezone(timedelta(hours=9))


def token(role: str = "officer", user_id: int = 2) -> str:
    return create_access_token(CurrentUser(user_id=user_id, login_id=f"test_{role}", name="테스트", role=role))[0]


LIST_ROW = {
    "violation_id": 9030, "detected_at": datetime(2026, 12, 24, 17, 58, tzinfo=KST),
    "lot_id": 86, "lot_name": "사직동 공영주차장", "slot_no": 1, "distance_m": 320,
    "plate_number": "12가3456", "violation_type": "무표지주차", "status": "미처리", "detected_by": "ai",
    "image_path": None, "lat": 35.137, "lon": 126.913, "video_path": None,
    "ended_at": None, "ongoing": True, "duration_min": 2,
}

DETAIL_ROW = {
    "violation_id": 9030, "detected_at": datetime(2026, 12, 24, 17, 58, tzinfo=KST), "ended_at": None,
    "ongoing": True, "duration_min": 2, "violation_type": "무표지주차", "plate_number": "12가3456",
    "detected_by": "ai", "status": "미처리", "handled_at": None, "handled_by": None, "handled_by_name": None,
    "handle_memo": None, "image_path": None, "video_path": None, "lot_id": 86, "lot_name": "사직동 공영주차장",
    "slot_no": 1, "district": "남구", "category": "공영", "address": "광주광역시 남구 …", "disabled_spaces": 2,
    "lat": 35.137, "lon": 126.913, "festival_id": 23, "festival_name": "양림 크리스마스", "festival_distance_m": 320,
    "confidence": 93, "device_id": "CAM-0066",
}

STATUS_ROW = {
    "violation_id": 9030, "status": "확인중", "handled_at": datetime(2026, 12, 24, 18, 3, tzinfo=KST),
    "handled_by": 2, "handled_by_name": "테스트", "handle_memo": "현장 이동",
}

LOG_ROWS = [
    {"log_id": 1, "at": datetime(2026, 12, 24, 17, 58, tzinfo=KST), "action": "AI 위반 의심 탐지",
     "status": "미처리", "user_id": None, "user_name": None, "memo": None, "is_dummy": False},
    {"log_id": 2, "at": datetime(2026, 12, 24, 18, 3, tzinfo=KST), "action": "현장 확인 시작",
     "status": "확인중", "user_id": 2, "user_name": "테스트", "memo": "현장 이동", "is_dummy": False},
]


class ListTests(unittest.TestCase):
    def test_needs_login(self):
        status, _ = call("GET", "/api/admin/violations")
        self.assertEqual(status, 401)

    def test_viewer_can_read(self):
        with patch("services.violations.fetch_all", return_value=[LIST_ROW]):
            status, body = call("GET", "/api/admin/violations", token=token("viewer"))
        self.assertEqual(status, 200)
        self.assertEqual(body[0]["plate_number"], "12가3456")

    def test_query_params_passed_in_order(self):
        path = ("/api/admin/violations?festivalId=23&from=2026-12-24T00:00:00%2B09:00"
                "&to=2026-12-24T18:00:00%2B09:00&status=%EB%AF%B8%EC%B2%98%EB%A6%AC&radius=500&limit=20&offset=40")
        with patch("services.violations.fetch_all", return_value=[]) as fake:
            status, body = call("GET", path, token=token())
        self.assertEqual((status, body), (200, []))
        self.assertIn("api_violation_list", fake.call_args.args[0])
        fid, start, end, st, radius, limit, offset = fake.call_args.args[1]
        self.assertEqual((fid, st, radius, limit, offset), (23, "미처리", 500, 20, 40))
        self.assertEqual(start, datetime(2026, 12, 24, 0, 0, tzinfo=KST))
        self.assertEqual(end, datetime(2026, 12, 24, 18, 0, tzinfo=KST))

    def test_defaults(self):
        with patch("services.violations.fetch_all", return_value=[]) as fake:
            call("GET", "/api/admin/violations", token=token())
        self.assertEqual(fake.call_args.args[1], (None, None, None, None, 1000, 50, 0))

    def test_bad_status_422(self):
        status, _ = call("GET", "/api/admin/violations?status=bad", token=token())
        self.assertEqual(status, 422)


class DetailTests(unittest.TestCase):
    def test_ok(self):
        with patch("services.violations.fetch_one", return_value=DETAIL_ROW):
            status, body = call("GET", "/api/admin/violations/9030", token=token())
        self.assertEqual(status, 200)
        self.assertEqual(body["festival_name"], "양림 크리스마스")
        self.assertEqual((body["confidence"], body["device_id"]), (93, "CAM-0066"))

    def test_not_found(self):
        with patch("services.violations.fetch_one", return_value=None):
            status, body = call("GET", "/api/admin/violations/1", token=token())
        self.assertEqual((status, body), (404, {"detail": "위반 기록을 찾을 수 없습니다."}))


class StatusTests(unittest.TestCase):
    def test_officer_sets_status_with_own_user_id(self):
        with patch("services.violations.fetch_one", return_value=STATUS_ROW) as fake:
            status, body = call("PATCH", "/api/admin/violations/9030",
                                {"status": "확인중", "memo": "현장 이동"}, token("officer", user_id=2))
        self.assertEqual(status, 200)
        self.assertEqual(body["handled_by_name"], "테스트")
        self.assertIn("api_violation_set_status", fake.call_args.args[0])
        self.assertEqual(fake.call_args.args[1], (9030, "확인중", 2, "현장 이동"))

    def test_all_new_statuses_accepted(self):
        for st in ("미처리", "확인중", "정상이용", "계도", "과태료부과", "오탐"):
            with self.subTest(status=st), patch("services.violations.fetch_one",
                                                return_value={**STATUS_ROW, "status": st}):
                code, _ = call("PATCH", "/api/admin/violations/9030", {"status": st}, token())
                self.assertEqual(code, 200)

    def test_bad_status_422(self):
        code, _ = call("PATCH", "/api/admin/violations/9030", {"status": "단속"}, token())
        self.assertEqual(code, 422)

    def test_viewer_forbidden_before_db(self):
        with patch("services.violations.fetch_one") as fake:
            code, _ = call("PATCH", "/api/admin/violations/9030", {"status": "계도"}, token("viewer"))
        self.assertEqual(code, 403)
        fake.assert_not_called()

    def test_db_42501_becomes_403(self):
        with patch("services.violations.fetch_one",
                   side_effect=psycopg.errors.InsufficientPrivilege("비활성 사용자")):
            code, body = call("PATCH", "/api/admin/violations/9030", {"status": "계도"}, token())
        self.assertEqual((code, body), (403, {"detail": "권한이 없습니다."}))

    def test_db_check_violation_becomes_400(self):
        with patch("services.violations.fetch_one", side_effect=psycopg.errors.CheckViolation("status")):
            code, _ = call("PATCH", "/api/admin/violations/9030", {"status": "계도"}, token())
        self.assertEqual(code, 400)

    def test_not_found(self):
        with patch("services.violations.fetch_one", return_value=None):
            code, _ = call("PATCH", "/api/admin/violations/1", {"status": "계도"}, token())
        self.assertEqual(code, 404)

    def test_needs_login(self):
        code, _ = call("PATCH", "/api/admin/violations/9030", {"status": "계도"})
        self.assertEqual(code, 401)


class LogTests(unittest.TestCase):
    def test_logs(self):
        with patch("services.violations.fetch_all", return_value=LOG_ROWS):
            code, body = call("GET", "/api/admin/violations/9030/logs", token=token("viewer"))
        self.assertEqual(code, 200)
        self.assertEqual([r["action"] for r in body], ["AI 위반 의심 탐지", "현장 확인 시작"])

    def test_logs_unknown_violation_404(self):
        with patch("services.violations.fetch_all", return_value=[]), \
             patch("services.violations.fetch_one", return_value=None):
            code, _ = call("GET", "/api/admin/violations/1/logs", token=token())
        self.assertEqual(code, 404)

    def test_logs_existing_but_empty_200(self):
        with patch("services.violations.fetch_all", return_value=[]), \
             patch("services.violations.fetch_one", return_value={"ok": 1}):
            code, body = call("GET", "/api/admin/violations/5/logs", token=token())
        self.assertEqual((code, body), (200, []))

    def test_add_memo(self):
        row = {"log_id": 3, "at": datetime(2026, 12, 24, 18, 5, tzinfo=KST), "action": "메모",
               "user_id": 2, "memo": "차주와 통화함"}
        with patch("services.violations.fetch_one", return_value=row) as fake:
            code, body = call("POST", "/api/admin/violations/9030/logs", {"memo": "차주와 통화함"}, token())
        self.assertEqual(code, 201)
        self.assertEqual(body["memo"], "차주와 통화함")
        self.assertEqual(fake.call_args.args[1], (9030, 2, "차주와 통화함"))

    def test_memo_blank_400_and_viewer_403(self):
        code, _ = call("POST", "/api/admin/violations/9030/logs", {"memo": "   "}, token())
        self.assertEqual(code, 400)
        code, _ = call("POST", "/api/admin/violations/9030/logs", {"memo": "hi"}, token("viewer"))
        self.assertEqual(code, 403)

    def test_memo_unknown_violation_404(self):
        with patch("services.violations.fetch_one", return_value=None):
            code, _ = call("POST", "/api/admin/violations/1/logs", {"memo": "hi"}, token())
        self.assertEqual(code, 404)


if __name__ == "__main__":
    unittest.main()
