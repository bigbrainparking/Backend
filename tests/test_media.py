"""증거 사진·영상 API 와 CORS 테스트. 임시 폴더를 MEDIA_ROOT 로 써서 DB·서버 없이 돈다."""

import asyncio
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret-1234")

from main import app  # noqa: E402
from schemas.auth import CurrentUser  # noqa: E402
from security import create_access_token  # noqa: E402
import test_auth  # noqa: E402,F401  활동 기록이 실제 DB 에 남지 않게 막아 줌

JPG = "ai/20261224/20250817_182931_s1_t003_00003.jpg"


def raw_call(path: str, headers: dict[str, str] | None = None, method: str = "GET") -> tuple[int, dict, bytes]:
    sent = []
    first = [True]

    async def receive():
        # 첫 번째는 요청 본문, 그다음은 연결이 끊길 때까지 기다림 (FileResponse 가 끊김을 감시함)
        if first[0]:
            first[0] = False
            return {"type": "http.request", "body": b"", "more_body": False}
        await asyncio.Event().wait()

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
        "method": method, "scheme": "http", "path": path, "raw_path": path.encode(),
        "query_string": b"", "headers": [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()],
        "client": ("211.0.0.1", 0), "server": ("127.0.0.1", 80),
    }
    asyncio.run(app(scope, receive, send))
    start = next(m for m in sent if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return start["status"], {k.decode(): v.decode() for k, v in start["headers"]}, body


def auth() -> dict[str, str]:
    token = create_access_token(CurrentUser(user_id=3, login_id="test_officer", name="테스트", role="officer"))[0]
    return {"Authorization": f"Bearer {token}"}


class MediaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name) / "media"
        (root / "ai/20261224").mkdir(parents=True)
        (root / JPG).write_bytes(b"\xff\xd8jpeg")
        (root / "ai/20261224/clip.mp4").write_bytes(b"mp4data")
        (root / "ai/20261224/notes.txt").write_text("x")
        (Path(self.tmp.name) / "secret.jpg").write_bytes(b"outside")  # /media 밖
        self.old = os.environ.get("MEDIA_ROOT")
        os.environ["MEDIA_ROOT"] = str(root)

    def tearDown(self):
        if self.old is None:
            os.environ.pop("MEDIA_ROOT", None)
        else:
            os.environ["MEDIA_ROOT"] = self.old
        self.tmp.cleanup()

    def test_needs_login(self):
        status, _, _ = raw_call(f"/api/admin/media/{JPG}")
        self.assertEqual(status, 401)

    def test_returns_image(self):
        status, headers, body = raw_call(f"/api/admin/media/{JPG}", auth())
        self.assertEqual(status, 200)
        self.assertEqual(headers["content-type"], "image/jpeg")
        self.assertEqual(body, b"\xff\xd8jpeg")

    def test_returns_video(self):
        status, headers, body = raw_call("/api/admin/media/ai/20261224/clip.mp4", auth())
        self.assertEqual(status, 200)
        self.assertEqual(headers["content-type"], "video/mp4")
        self.assertEqual(body, b"mp4data")

    def test_blocks_escape_and_other_files(self):
        for path in ("/api/admin/media/../secret.jpg", "/api/admin/media/ai/../../secret.jpg",
                     "/api/admin/media/ai/%2E%2E/%2E%2E/secret.jpg", "/api/admin/media/ai/20261224/notes.txt",
                     "/api/admin/media/ai/20261224/none.jpg", "/api/admin/media/ai/20261224"):
            status, _, body = raw_call(path, auth())
            self.assertIn(status, (404,), path)
            self.assertNotEqual(body, b"outside", path)


class CorsTests(unittest.TestCase):
    def test_public_get_has_cors_header(self):
        _, headers, _ = raw_call("/api/admin/media/x.jpg", {"Origin": "https://m.example.com"})
        self.assertEqual(headers.get("access-control-allow-origin"), "*")

    def test_preflight_allows_get(self):
        status, headers, _ = raw_call("/api/festivals", {
            "Origin": "https://m.example.com", "Access-Control-Request-Method": "GET"}, method="OPTIONS")
        self.assertEqual(status, 200)
        self.assertIn("GET", headers.get("access-control-allow-methods", ""))


if __name__ == "__main__":
    unittest.main()
