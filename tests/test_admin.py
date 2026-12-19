"""⑭ 계정·기관·로그인 기록, ⑮ 알림 테스트 (DB 응답 흉내)."""

import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import psycopg

os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret-1234")

from test_auth import call  # noqa: E402
from test_violations import token  # noqa: E402

KST = timezone(timedelta(hours=9))
ADMIN = token("admin", user_id=1)
USER_ROW = {"user_id": 2, "login_id": "test_officer", "name": "김단속", "role": "officer", "org_id": 1,
            "org_name": "광주광역시", "email": None, "phone": None, "is_active": True, "locked": False,
            "last_login_at": None, "created_at": datetime(2026, 12, 19, tzinfo=KST)}
NEW_USER = {"login_id": "officer2", "temp_password": "temp-pass-1", "name": "이단속"}
NOTI_ROW = {"notification_id": 1, "type": "violation", "title": "[무표지주차] 양림동 공영주차장 1번 면",
            "body": "AI 감지", "created_at": datetime(2026, 12, 24, 18, 3, tzinfo=KST), "is_read": False,
            "read_at": None, "read_by_name": None, "violation_id": 9030, "festival_id": None, "lot_id": 66,
            "lat": 35.1, "lon": 126.9}


class AdminOnlyTests(unittest.TestCase):
    def test_officer_and_viewer_forbidden(self):
        for role in ("officer", "viewer"):
            for method, path, body in (("GET", "/api/admin/users", None), ("POST", "/api/admin/users", NEW_USER),
                                       ("GET", "/api/admin/orgs", None), ("GET", "/api/admin/login-logs", None)):
                with self.subTest(role=role, path=path, method=method):
                    self.assertEqual(call(method, path, body, token(role))[0], 403)

    def test_needs_login(self):
        self.assertEqual(call("GET", "/api/admin/users")[0], 401)


class UserTests(unittest.TestCase):
    def test_list(self):
        with patch("services.admin.fetch_all", return_value=[USER_ROW]):
            code, body = call("GET", "/api/admin/users", token=ADMIN)
        self.assertEqual(code, 200)
        self.assertNotIn("password_hash", body[0])

    def test_create(self):
        with patch("services.admin.fetch_one", return_value={"user_id": 7}) as fake:
            code, body = call("POST", "/api/admin/users", NEW_USER, ADMIN)
        self.assertEqual((code, body), (201, {"user_id": 7}))
        self.assertEqual(fake.call_args.args[1], ("officer2", "temp-pass-1", "이단속", "officer", None, None, None))

    def test_create_validation_and_duplicate(self):
        self.assertEqual(call("POST", "/api/admin/users", {**NEW_USER, "login_id": "a b"}, ADMIN)[0], 422)
        self.assertEqual(call("POST", "/api/admin/users", {**NEW_USER, "temp_password": "short"}, ADMIN)[0], 422)
        self.assertEqual(call("POST", "/api/admin/users", {**NEW_USER, "role": "boss"}, ADMIN)[0], 422)
        with patch("services.admin.fetch_one", side_effect=psycopg.errors.UniqueViolation("dup")):
            self.assertEqual(call("POST", "/api/admin/users", NEW_USER, ADMIN)[0], 409)

    def test_update_named_args_only_given(self):
        with patch("services.admin.fetch_one", return_value={"ok": True}) as fake:
            code, _ = call("PATCH", "/api/admin/users/2", {"role": "viewer", "is_active": False}, ADMIN)
        self.assertEqual(code, 200)
        self.assertEqual(fake.call_args.args[0], "SELECT api_user_update(%s, p_role => %s, p_is_active => %s) AS ok")
        self.assertEqual(fake.call_args.args[1], (2, "viewer", False))

    def test_update_null_clears_email_phone_org(self):
        with patch("services.admin.fetch_one", return_value={"ok": True}) as fake:
            code, _ = call("PATCH", "/api/admin/users/2",
                           {"email": None, "phone": None, "org_id": None, "name": None}, ADMIN)
        self.assertEqual(code, 200)
        self.assertEqual(fake.call_args.args[0],
                         "SELECT api_user_update(%s, p_org_id => %s, p_email => %s, p_phone => %s) AS ok")
        self.assertEqual(fake.call_args.args[1], (2, 0, "", ""))

    def test_update_only_null_name_is_nothing(self):
        self.assertEqual(call("PATCH", "/api/admin/users/2", {"name": None}, ADMIN)[0], 400)

    def test_update_empty_404_and_self_guard(self):
        self.assertEqual(call("PATCH", "/api/admin/users/2", {}, ADMIN)[0], 400)
        with patch("services.admin.fetch_one", return_value={"ok": False}):
            self.assertEqual(call("PATCH", "/api/admin/users/99", {"name": "x"}, ADMIN)[0], 404)
        with patch("services.admin.fetch_one") as fake:
            self.assertEqual(call("PATCH", "/api/admin/users/1", {"is_active": False}, ADMIN)[0], 400)
            self.assertEqual(call("PATCH", "/api/admin/users/1", {"role": "officer"}, ADMIN)[0], 400)
            fake.assert_not_called()
        with patch("services.admin.fetch_one", return_value={"ok": True}):
            self.assertEqual(call("PATCH", "/api/admin/users/1", {"name": "관리자"}, ADMIN)[0], 200)

    def test_reset_password(self):
        with patch("services.admin.fetch_one", return_value={"ok": True}) as fake:
            code, _ = call("POST", "/api/admin/users/2/reset-password", {"temp_password": "temp-pass-2"}, ADMIN)
        self.assertEqual(code, 200)
        self.assertEqual(fake.call_args.args[1], (2, "temp-pass-2"))
        with patch("services.admin.fetch_one", return_value={"ok": False}):
            self.assertEqual(call("POST", "/api/admin/users/99/reset-password",
                                  {"temp_password": "temp-pass-2"}, ADMIN)[0], 404)


class OrgAndLogTests(unittest.TestCase):
    def test_orgs(self):
        with patch("services.admin.fetch_all", return_value=[{"org_id": 1, "name": "광주광역시", "district": None,
                                                              "users": 2}]):
            self.assertEqual(call("GET", "/api/admin/orgs", token=ADMIN)[0], 200)
        with patch("services.admin.fetch_one", return_value={"org_id": 3}) as fake:
            code, body = call("POST", "/api/admin/orgs", {"name": "남구청", "district": "남구"}, ADMIN)
        self.assertEqual((code, body), (201, {"org_id": 3}))
        self.assertEqual(fake.call_args.args[1], ("남구청", "남구"))

    def test_login_logs(self):
        row = {"log_id": 1, "logged_at": datetime(2026, 12, 19, 14, 0, tzinfo=KST), "login_id": "test_admin",
               "user_name": "관리자", "result": "ok", "ip": "127.0.0.1"}
        with patch("services.admin.fetch_all", return_value=[row]) as fake:
            code, _ = call("GET", "/api/admin/login-logs?userId=1&limit=20", token=ADMIN)
        self.assertEqual(code, 200)
        self.assertEqual(fake.call_args.args[1], (1, 20))


class NotificationTests(unittest.TestCase):
    def test_unread_count_any_role(self):
        with patch("services.admin.fetch_one", return_value={"n": 4}):
            self.assertEqual(call("GET", "/api/admin/notifications/unread-count", token=token("viewer")),
                             (200, {"count": 4}))

    def test_list(self):
        with patch("services.admin.fetch_all", return_value=[NOTI_ROW]) as fake:
            code, body = call("GET", "/api/admin/notifications?unreadOnly=true&limit=10", token=token())
        self.assertEqual(code, 200)
        self.assertEqual(body[0]["violation_id"], 9030)
        self.assertEqual(fake.call_args.args[1], (True, 10, 0))

    def test_read_one_and_all(self):
        with patch("services.admin.fetch_one", return_value={"n": 1}) as fake:
            self.assertEqual(call("PATCH", "/api/admin/notifications/5/read", {}, token("officer", 2)),
                             (200, {"updated": 1}))
        self.assertEqual(fake.call_args.args[1], (5, 2))
        with patch("services.admin.fetch_one", return_value={"n": 7}) as fake:
            self.assertEqual(call("PATCH", "/api/admin/notifications/read-all", {}, token("officer", 2)),
                             (200, {"updated": 7}))
        self.assertEqual(fake.call_args.args[1], (None, 2))

    def test_viewer_cannot_mark_read(self):
        self.assertEqual(call("PATCH", "/api/admin/notifications/5/read", {}, token("viewer"))[0], 403)
        self.assertEqual(call("GET", "/api/admin/notifications")[0], 401)


if __name__ == "__main__":
    unittest.main()
