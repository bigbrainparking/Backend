"""활동 기록 테스트: 누가 차량번호·증거 파일을 봤는지, 어느 관리자가 계정을 바꿨는지."""

import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import psycopg

from test_admin import ADMIN, NEW_USER, USER_ROW
from test_auth import call
from test_media import raw_call
from test_violations import DETAIL_ROW, LIST_ROW, token

import database

KST = timezone(timedelta(hours=9))
IP = "211.0.0.1"  # test_auth.call 의 client


class ViewTests(unittest.TestCase):
    def setUp(self):
        patcher = patch("services.audit.fetch_one", return_value={"ok": True})
        self.audit = patcher.start()
        self.addCleanup(patcher.stop)

    def recorded(self):
        return [c.args[1] for c in self.audit.call_args_list]

    def test_violation_list_and_detail(self):
        with patch("services.violations.fetch_all", return_value=[LIST_ROW]):
            call("GET", "/api/admin/violations", token=token(user_id=3))
        with patch("services.violations.fetch_one", return_value=DETAIL_ROW):
            call("GET", "/api/admin/violations/9030", token=token(user_id=3))
        self.assertEqual(self.recorded(), [(3, "위반 목록 조회", None, None, IP, 10),
                                           (3, "위반 상세 조회", "violation", "9030", IP, 10)])

    def test_festival_detections(self):
        with patch("services.festival_ops.fetch_all", return_value=[]), \
             patch("services.festival_ops.festival_exists", return_value=True):
            self.assertEqual(call("GET", "/api/admin/festivals/23/detections", token=token(user_id=3))[0], 200)
        self.assertEqual(self.recorded(), [(3, "위반 목록 조회", None, None, IP, 10)])

    def test_user_list(self):
        with patch("services.admin.fetch_all", return_value=[USER_ROW]):
            call("GET", "/api/admin/users", token=ADMIN)
        self.assertEqual(self.recorded(), [(1, "계정 목록 조회", None, None, IP, 10)])

    def test_media(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, {"MEDIA_ROOT": root}):
            (Path(root) / "ai").mkdir()
            (Path(root) / "ai/a.jpg").write_bytes(b"x")
            headers = {"Authorization": f"Bearer {token(user_id=3)}"}
            self.assertEqual(raw_call("/api/admin/media/ai/a.jpg", headers)[0], 200)
            self.assertEqual(raw_call("/api/admin/media/ai/none.jpg", headers)[0], 404)
            self.assertEqual(raw_call("/api/admin/media/ai/a.jpg")[0], 401)
        self.assertEqual(self.recorded(), [(3, "증거 파일 열람", "media", "ai/a.jpg", IP, 10)])

    def test_nothing_recorded_when_not_shown(self):
        with patch("services.violations.fetch_one", return_value=None):
            self.assertEqual(call("GET", "/api/admin/violations/1", token=token())[0], 404)
        self.assertEqual(call("GET", "/api/admin/violations/1")[0], 401)
        self.audit.assert_not_called()

    def test_response_survives_audit_failure(self):
        # 서버 DB 에 15_audit.sql 이 아직 없을 때
        self.audit.side_effect = psycopg.errors.UndefinedFunction("api_audit_write")
        with patch("services.violations.fetch_one", return_value=DETAIL_ROW), \
             self.assertLogs("uvicorn.error", "ERROR"):
            self.assertEqual(call("GET", "/api/admin/violations/9030", token=token())[0], 200)


class ActorTests(unittest.TestCase):
    def test_account_changes_pass_admin(self):
        for method, path, body, row in (
            ("POST", "/api/admin/users", NEW_USER, {"user_id": 7}),
            ("PATCH", "/api/admin/users/2", {"role": "viewer"}, {"ok": True}),
            ("POST", "/api/admin/users/2/reset-password", {"temp_password": "temp-pass-2"}, {"ok": True}),
        ):
            with self.subTest(path=path), patch("services.admin.fetch_one", return_value=row) as fake:
                call(method, path, body, ADMIN)
                self.assertEqual(fake.call_args.kwargs, {"actor": (1, IP)})

    def test_fetch_one_sets_actor_on_same_cursor(self):
        connect = MagicMock()
        cursor = connect.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        with patch("database.psycopg.connect", connect):
            database.fetch_one("SELECT 1", (), actor=(1, None))
            self.assertEqual(connect.call_count, 1)
        first, second = cursor.execute.call_args_list
        self.assertIn("app.user_id", first.args[0])
        self.assertEqual(first.args[1], ("1", ""))
        self.assertEqual(second.args, ("SELECT 1", ()))


class ActivityListTests(unittest.TestCase):
    ROW = {"at": datetime(2026, 12, 24, 18, 0, tzinfo=KST), "user_id": 3, "login_id": "test_officer",
           "employee_no": None, "action": "위반 상세 조회", "target_type": "violation", "target_id": "9030",
           "ip": IP, "detail": None}

    def test_only_given_args(self):
        with patch("services.audit.fetch_all", return_value=[self.ROW]) as fake:
            code, body = call("GET", "/api/admin/activity-logs?userId=3", token=ADMIN)
        self.assertEqual((code, body[0]["target_id"]), (200, "9030"))
        self.assertEqual(fake.call_args.args,
                         ("SELECT * FROM api_activity_list(p_user_id => %s, p_limit => %s)", (3, 200)))

    def test_admin_only(self):
        self.assertEqual(call("GET", "/api/admin/activity-logs", token=token("officer"))[0], 403)
        self.assertEqual(call("GET", "/api/admin/activity-logs")[0], 401)


if __name__ == "__main__":
    unittest.main()
