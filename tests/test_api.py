import asyncio
import json
import unittest
from datetime import date
from unittest.mock import patch

from database import fetch_all
from main import app
from schemas.festivals import Festival
from services.festivals import festival_list_query


def request(path: str, query: str = "") -> tuple[int, object]:
    """Call the ASGI app without an extra HTTP client dependency."""
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": query.encode(),
        "headers": [],
        "client": ("127.0.0.1", 0),
        "server": ("127.0.0.1", 80),
    }
    asyncio.run(app(scope, receive, send))
    status = next(m["status"] for m in sent if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return status, json.loads(body)


class ApiTests(unittest.TestCase):
    def test_existing_dummy_response(self):
        status, body = request("/api/v1/stats/hourly-matrix")
        self.assertEqual(status, 200)
        self.assertEqual(len(body), 3)
        self.assertEqual(body[0], {
            "device_id": "PARK-001",
            "hour_start": "2026-12-01T09:00:00+09:00",
            "actual_utilization_rate": 15.2,
        })

    def test_database_health(self):
        self.assertEqual(request("/health/db"), (200, {"status": "ok"}))

    def test_festivals_match_database(self):
        status, body = request("/api/festivals", "today=2026-10-08")
        self.assertEqual(status, 200)
        rows = fetch_all(*festival_list_query(date(2026, 10, 8)))
        self.assertEqual(len(body), len(rows))
        self.assertGreater(len(body), 0)
        for item, row in zip(body, rows):
            self.assertEqual(item, Festival.model_validate(row).model_dump(mode="json"))

    def test_festivals_include_short_name(self):
        row = {"festival_id": 23, "name": "2026 양림 크리스마스 문화축제", "short_name": "양림 크리스마스",
               "venue": "양림동 일대", "district": "남구", "start_date": date(2026, 12, 1),
               "end_date": date(2026, 12, 31), "status": "진행중", "d_day": -18, "lat": 35.13, "lon": 126.91,
               "lots_1km": 40, "disabled_spaces_1km": 30, "has_data": True, "ordinality": 1}
        with patch("services.festivals.fetch_all", return_value=[row]) as fake:
            status, body = request("/api/festivals", "today=2026-12-19")
        self.assertEqual(status, 200)
        self.assertEqual(body[0]["short_name"], "양림 크리스마스")
        self.assertNotIn("ordinality", body[0])
        query, params = fake.call_args.args
        self.assertIn("short_name", query)
        self.assertEqual(params, (date(2026, 12, 19),))

    def test_invalid_date(self):
        status, _ = request("/api/festivals", "today=not-a-date")
        self.assertEqual(status, 422)

    def test_database_connection_failure(self):
        from config import database_settings

        settings = database_settings()
        settings["port"] = 1
        with patch("database.database_settings", return_value=settings):
            for path in ("/health/db", "/api/festivals"):
                status, body = request(path)
                self.assertEqual(status, 503)
                self.assertEqual(body, {"detail": "데이터베이스에 연결할 수 없습니다."})
                self.assertNotIn(str(settings["password"]), json.dumps(body))


if __name__ == "__main__":
    unittest.main()
