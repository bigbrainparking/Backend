"""대민용 routers/public.py 테스트. requirements 에 httpx 가 없어서 TestClient 대신 ASGI 를 직접 부른다."""
import asyncio
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from fastapi import FastAPI

from main import app
from routers import public

ROW = {"lot_id": 66, "name": "양림동 공영주차장", "category": "공영", "fee_type": "유료",
       "address": "광주광역시 남구", "distance_m": 60, "total_spaces": 30, "disabled_spaces": 1,
       "disabled_free": 1, "general_occupancy": 0.9, "status": "여유", "lat": 35.1, "lon": 126.9}


def get(target_app, path: str, params: dict | None = None) -> tuple[int, bytes]:
    sent = []
    first = [True]

    async def receive():
        # 첫 번째는 요청 본문, 그다음은 연결이 끊길 때까지 기다림.
        # 파일 응답(StaticFiles)은 끊김을 감시하는데, 매번 요청을 돌려주면 무한 반복으로 멈춘다 (test_media 와 같은 방식)
        if first[0]:
            first[0] = False
            return {"type": "http.request", "body": b"", "more_body": False}
        await asyncio.Event().wait()

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET",
             "scheme": "http", "path": path, "raw_path": path.encode(), "root_path": "",
             "query_string": urlencode(params or {}).encode(), "headers": [],
             "client": ("127.0.0.1", 0), "server": ("127.0.0.1", 80)}
    asyncio.run(target_app(scope, receive, send))
    status = next(m["status"] for m in sent if m["type"] == "http.response.start")
    return status, b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")


class NearbyTest(unittest.TestCase):
    def test_nearby_passes_params_in_order(self):
        with patch("routers.public.fetch_all", return_value=[ROW]) as fetch:
            status, body = get(app, "/api/parking/nearby", {"lat": 35.1395, "lon": 126.9147})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)[0]["lot_id"], 66)
        self.assertEqual(fetch.call_args.args[1], (35.1395, 126.9147, 500, None, 30))

    def test_nearby_needs_no_login(self):
        with patch("routers.public.fetch_all", return_value=[]):
            status, _ = get(app, "/api/parking/nearby", {"lat": 35.1, "lon": 126.9, "radius": 1000,
                                                         "at": "2026-12-24T18:00:00+09:00", "limit": 5})
        self.assertEqual(status, 200)

    def test_nearby_rejects_bad_input(self):
        self.assertEqual(get(app, "/api/parking/nearby", {"lat": 35.1})[0], 422)
        self.assertEqual(get(app, "/api/parking/nearby", {"lat": 35.1, "lon": 126.9, "radius": 5000})[0], 422)


class MountPublicTest(unittest.TestCase):
    def make_app(self, directory: str) -> FastAPI:
        test_app = FastAPI()
        with patch.dict(os.environ, {"PUBLIC_DIR": directory}):
            public.mount_public(test_app)
        return test_app

    def test_serves_index_but_not_dot_files(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
                f.write("<!DOCTYPE html><title>대민</title>")
            os.makedirs(os.path.join(d, ".git"))
            with open(os.path.join(d, ".git", "config"), "w") as f:
                f.write("[remote]")
            with open(os.path.join(d, ".env"), "w") as f:
                f.write("SECRET=1")
            test_app = self.make_app(d)
            status, body = get(test_app, "/public/")
            self.assertEqual(status, 200)
            self.assertIn("대민", body.decode())
            self.assertEqual(get(test_app, "/public/index.html")[0], 200)
            self.assertEqual(get(test_app, "/public/.git/config")[0], 404)
            self.assertEqual(get(test_app, "/public/.env")[0], 404)

    def test_skips_when_dir_missing(self):
        self.assertEqual(get(self.make_app("/nonexistent-dir"), "/public/")[0], 404)


if __name__ == "__main__":
    unittest.main()
