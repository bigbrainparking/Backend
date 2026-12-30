"""⑬ 로그인 · JWT · 비밀번호 변경 테스트.

DB 없이 돌아가도록 services.auth.fetch_one 을 바꿔치기한다. 실제 계정 확인은 Swagger 에서 한다.
"""

import asyncio
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt
import psycopg

os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret-1234")

from main import app  # noqa: E402

# 테스트가 실제 DB 에 활동 기록을 남기지 않게 막는다 (audit_log 는 지울 수 없음)
patch("services.audit.fetch_one", return_value={"ok": True}).start()

KST = timezone(timedelta(hours=9))


def call(method: str, path: str, body: dict | None = None, token: str | None = None) -> tuple[int, object]:
    sent = []
    raw = json.dumps(body).encode() if body is not None else b""

    async def receive():
        return {"type": "http.request", "body": raw, "more_body": False}

    async def send(message):
        sent.append(message)

    path, _, query = path.partition("?")
    headers = [(b"content-type", b"application/json")]
    if token:
        headers.append((b"authorization", f"Bearer {token}".encode()))
    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
        "method": method, "scheme": "http", "path": path, "raw_path": path.encode(),
        "query_string": query.encode(), "headers": headers,
        "client": ("211.0.0.1", 0), "server": ("127.0.0.1", 80),
    }
    asyncio.run(app(scope, receive, send))
    status = next(m["status"] for m in sent if m["type"] == "http.response.start")
    data = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return status, json.loads(data)


OK_ROW = {
    "result": "ok", "user_id": 2, "login_id": "officer1", "name": "김단속", "role": "officer",
    "org_id": 1, "org_name": "광주광역시", "must_change_password": False, "locked_until": None,
}


def fail_row(result: str, locked_until=None) -> dict:
    return {"result": result, "user_id": None, "login_id": None, "name": None, "role": None,
            "org_id": None, "org_name": None, "must_change_password": None, "locked_until": locked_until}


def login_token(row=OK_ROW) -> str:
    with patch("services.auth.fetch_one", return_value=row):
        status, body = call("POST", "/api/auth/login", {"login_id": "officer1", "password": "pw-123456"})
    assert status == 200, body
    return body["access_token"]


class LoginTests(unittest.TestCase):
    def test_login_ok_returns_token_and_passes_ip(self):
        with patch("services.auth.fetch_one", return_value=OK_ROW) as fake:
            status, body = call("POST", "/api/auth/login", {"login_id": "officer1", "password": "pw-123456"})
        self.assertEqual(status, 200)
        self.assertEqual(body["token_type"], "bearer")
        self.assertEqual(body["expires_in"], 480 * 60)
        self.assertEqual(body["user"]["role"], "officer")
        self.assertFalse(body["user"]["must_change_password"])
        self.assertIn("api_login", fake.call_args.args[0])
        self.assertEqual(fake.call_args.args[1], ("officer1", "pw-123456", "211.0.0.1"))
        payload = jwt.decode(body["access_token"], os.environ["JWT_SECRET"], algorithms=["HS256"])
        self.assertEqual((payload["sub"], payload["role"]), ("2", "officer"))

    def test_wrong_password_and_no_user_look_the_same(self):
        for result in ("wrong_password", "no_user"):
            with self.subTest(result=result), patch("services.auth.fetch_one", return_value=fail_row(result)):
                status, body = call("POST", "/api/auth/login", {"login_id": "x", "password": "y"})
                self.assertEqual((status, body), (401, {"detail": "아이디 또는 비밀번호가 틀립니다."}))

    def test_locked_423(self):
        until = datetime(2026, 12, 24, 18, 10, tzinfo=KST)
        for result in ("locked", "wrong_password"):  # 5번째로 틀린 순간에도 잠김 안내
            with self.subTest(result=result), patch("services.auth.fetch_one", return_value=fail_row(result, until)):
                status, body = call("POST", "/api/auth/login", {"login_id": "x", "password": "y"})
                self.assertEqual(status, 423)
                self.assertEqual(body["detail"]["locked_until"], "2026-12-24T18:10:00+09:00")

    def test_inactive_403(self):
        with patch("services.auth.fetch_one", return_value=fail_row("inactive")):
            status, _ = call("POST", "/api/auth/login", {"login_id": "x", "password": "y"})
        self.assertEqual(status, 403)

    def test_missing_fields_422(self):
        status, _ = call("POST", "/api/auth/login", {"login_id": "admin"})
        self.assertEqual(status, 422)


class TokenTests(unittest.TestCase):
    def test_me_with_token(self):
        status, body = call("GET", "/api/auth/me", token=login_token())
        self.assertEqual(status, 200)
        self.assertEqual(body["login_id"], "officer1")

    def test_me_without_token_401(self):
        status, _ = call("GET", "/api/auth/me")
        self.assertEqual(status, 401)

    def test_bad_and_expired_token_401(self):
        expired = jwt.encode({"sub": "2", "login_id": "a", "role": "officer",
                              "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
                             os.environ["JWT_SECRET"], algorithm="HS256")
        forged = jwt.encode({"sub": "1", "login_id": "admin", "role": "admin",
                             "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
                            "some-other-secret-some-other-secret-123", algorithm="HS256")
        for token in ("not-a-token", expired, forged):
            with self.subTest(token=token[:10]):
                status, _ = call("GET", "/api/auth/me", token=token)
                self.assertEqual(status, 401)

    def test_kpi_needs_login(self):
        status, _ = call("GET", "/api/admin/festivals/11/kpi")
        self.assertEqual(status, 401)

    def test_public_apis_stay_open(self):
        with patch("services.dashboard.fetch_one", return_value={"geo": {"type": "FeatureCollection",
                                                                         "festival": {"festival_id": 11},
                                                                         "features": []}}):
            status, _ = call("GET", "/api/festivals/11/map")
        self.assertEqual(status, 200)


class PasswordTests(unittest.TestCase):
    def test_change_ok(self):
        token = login_token()
        with patch("services.auth.fetch_one", return_value={"ok": True}) as fake:
            status, body = call("POST", "/api/auth/password",
                                {"old_password": "old-pass-1", "new_password": "new-pass-1"}, token)
        self.assertEqual((status, body), (200, {"status": "ok"}))
        self.assertEqual(fake.call_args.args[1], (2, "old-pass-1", "new-pass-1"))

    def test_wrong_old_password_400(self):
        token = login_token()
        with patch("services.auth.fetch_one", return_value={"ok": False}):
            status, _ = call("POST", "/api/auth/password",
                             {"old_password": "nope", "new_password": "new-pass-1"}, token)
        self.assertEqual(status, 400)

    def test_db_rejects_short_password_400(self):
        token = login_token()
        with patch("services.auth.fetch_one", side_effect=psycopg.errors.InvalidParameterValue("too short")):
            status, _ = call("POST", "/api/auth/password",
                             {"old_password": "old-pass-1", "new_password": "12345678"}, token)
        self.assertEqual(status, 400)

    def test_short_new_password_422_and_login_required(self):
        status, _ = call("POST", "/api/auth/password", {"old_password": "a", "new_password": "short"},
                         login_token())
        self.assertEqual(status, 422)
        status, _ = call("POST", "/api/auth/password", {"old_password": "a", "new_password": "long-enough"})
        self.assertEqual(status, 401)


class SecretMissingTests(unittest.TestCase):
    def test_missing_secret_gives_500_not_crash(self):
        with patch.dict(os.environ, {"JWT_SECRET": ""}), \
             patch("services.auth.fetch_one", return_value=OK_ROW):
            status, body = call("POST", "/api/auth/login", {"login_id": "officer1", "password": "pw-123456"})
        self.assertEqual(status, 500)
        self.assertNotIn("JWT", json.dumps(body, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
