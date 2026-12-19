"""④⑤⑥⑧ 축제 차트, ㉓ 일별 요약, ⑯ 일별 KPI, ㉔ 구별 합계 테스트 (DB 응답 흉내)."""

import os
import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import patch

os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret-1234")

from test_auth import call  # noqa: E402
from test_violations import token  # noqa: E402

EXISTS = {"ok": 1}
PHASE_ROW = {"phase": "중", "phase_start": date(2026, 12, 1), "phase_end": date(2026, 12, 31), "days": 31,
             "avg_general_occupancy": Decimal("0.636"), "avg_disabled_occupancy": Decimal("0.416"),
             "disabled_capacity": 20, "peak_disabled_demand": 26, "peak_additional_needed": 6,
             "violations": 300, "violations_per_day": Decimal("9.7")}
TOP_ROW = {"rank": 1, "lot_id": 86, "name": "사직동 공영주차장", "district": "남구", "distance_m": 410,
           "disabled_spaces": 3, "violations": 11, "unhandled": 3, "top_type": "무표지주차", "lat": 35.1, "lon": 126.9}
KPI_ROW = {"day": date(2026, 12, 24), "violations": 10, "no_sign": 7, "sign_misuse": 2, "obstruction": 1,
           "unhandled": 3, "warned": 2, "fined": 2, "false_alarm": 1, "handled_rate": Decimal("50.0"),
           "avg_duration_min": Decimal("31.5"), "in_progress": 2, "normal_use": 0}
SUMMARY_ROW = {"day": date(2026, 12, 24), "total": 10, "unreviewed": 3, "in_progress": 2, "completed": 5,
               "hourly_counts": [0] * 18 + [3, 2, 1, 0, 0, 0], "zone_counts": {"66": 2, "86": 2}}
DISTRICT_ROWS = [{"district": d, "total": 5, "unreviewed": 1, "in_progress": 1, "completed": 3}
                 for d in ("동구", "서구", "남구", "북구", "광산구")]


def festival_call(path, rows, exists=EXISTS):
    with patch("services.festival_ops.fetch_one", return_value=exists), \
         patch("services.stats.fetch_all", return_value=rows) as fake:
        code, body = call("GET", path, token=token("viewer"))
    return code, body, fake


class FestivalChartTests(unittest.TestCase):
    def test_phases_named_args_default_radius_500(self):
        code, body, fake = festival_call("/api/admin/festivals/23/phases", [PHASE_ROW])
        self.assertEqual(code, 200)
        self.assertEqual(body[0]["violations_per_day"], 9.7)
        self.assertEqual(fake.call_args.args[0],
                         "SELECT * FROM api_festival_phase_compare(p_festival_id => %s, p_radius => %s)")
        self.assertEqual(fake.call_args.args[1], (23, 500))

    def test_hourly_and_daily_ok(self):
        hourly = {"phase": "중", "hour": 18, "avg_general_occupancy": None, "avg_disabled_occupancy": None,
                  "avg_disabled_demand": Decimal("22.1"), "disabled_capacity": 20,
                  "avg_additional_needed": Decimal("2.1"), "violations_per_day": Decimal("1.2")}
        self.assertEqual(festival_call("/api/admin/festivals/23/hourly", [hourly])[0], 200)
        daily = {"day": date(2026, 12, 24), "phase": "중", "avg_general_occupancy": None, "disabled_capacity": 20,
                 "peak_disabled_demand": None, "peak_hour": None, "additional_needed": None, "violations": 0}
        self.assertEqual(festival_call("/api/admin/festivals/23/daily", [daily])[0], 200)

    def test_top_phase_all_becomes_null(self):
        code, _, fake = festival_call("/api/admin/festivals/23/violations/top?phase=all&limit=5", [TOP_ROW])
        self.assertEqual(code, 200)
        self.assertEqual(fake.call_args.args[1], (23, None, 500, 5))

    def test_top_default_phase_and_bad_phase(self):
        _, _, fake = festival_call("/api/admin/festivals/23/violations/top", [TOP_ROW])
        self.assertEqual(fake.call_args.args[1], (23, "중", 500, 10))
        self.assertEqual(call("GET", "/api/admin/festivals/23/violations/top?phase=x", token=token())[0], 422)

    def test_unknown_festival_404_and_login(self):
        for path in ("phases", "hourly", "daily", "violations/top", "daily-summary"):
            with self.subTest(path=path):
                code, _, fake = festival_call(f"/api/admin/festivals/9999/{path}", [], exists=None)
                self.assertEqual(code, 404)
                fake.assert_not_called()
                self.assertEqual(call("GET", f"/api/admin/festivals/23/{path}")[0], 401)


class SummaryTests(unittest.TestCase):
    def test_daily_summary_with_range(self):
        code, body, fake = festival_call("/api/admin/festivals/23/daily-summary?from=2026-12-24&to=2026-12-25",
                                         [SUMMARY_ROW])
        self.assertEqual(code, 200)
        self.assertEqual(len(body[0]["hourly_counts"]), 24)
        self.assertEqual(body[0]["zone_counts"], {"66": 2, "86": 2})
        self.assertIn("p_from => %s, p_to => %s", fake.call_args.args[0])
        self.assertEqual(fake.call_args.args[1], (23, date(2026, 12, 24), date(2026, 12, 25), 500))

    def test_daily_summary_omits_missing_dates(self):
        _, _, fake = festival_call("/api/admin/festivals/23/daily-summary", [])
        self.assertNotIn("p_from", fake.call_args.args[0])
        self.assertEqual(fake.call_args.args[1], (23, 500))

    def test_bad_range_400(self):
        code, _ = call("GET", "/api/admin/festivals/23/daily-summary?from=2026-12-25&to=2026-12-24", token=token())
        self.assertEqual(code, 400)


class KpiDailyTests(unittest.TestCase):
    def test_all_festivals_last_7_days(self):
        with patch("services.stats.fetch_all", return_value=[KPI_ROW]) as fake:
            code, body = call("GET", "/api/admin/kpi/daily", token=token())
        self.assertEqual(code, 200)
        self.assertEqual(body[0]["normal_use"], 0)
        self.assertEqual(fake.call_args.args[0], "SELECT * FROM api_kpi_daily(p_radius => %s)")

    def test_with_festival_and_range(self):
        with patch("services.stats.fetch_all", return_value=[]) as fake:
            call("GET", "/api/admin/kpi/daily?festivalId=23&from=2026-12-20&to=2026-12-26", token=token())
        self.assertEqual(fake.call_args.args[1], (23, date(2026, 12, 20), date(2026, 12, 26), 500))

    def test_needs_login(self):
        self.assertEqual(call("GET", "/api/admin/kpi/daily")[0], 401)


class DistrictTests(unittest.TestCase):
    def test_five_rows(self):
        with patch("services.stats.fetch_all", return_value=DISTRICT_ROWS) as fake:
            code, body = call("GET", "/api/admin/stats/districts?from=2026-12-01&to=2026-12-31", token=token())
        self.assertEqual(code, 200)
        self.assertEqual([r["district"] for r in body], ["동구", "서구", "남구", "북구", "광산구"])
        self.assertEqual(fake.call_args.args[1], (date(2026, 12, 1), date(2026, 12, 31)))

    def test_no_args_uses_db_default(self):
        with patch("services.stats.fetch_all", return_value=DISTRICT_ROWS) as fake:
            call("GET", "/api/admin/stats/districts", token=token())
        self.assertEqual(fake.call_args.args, ("SELECT * FROM api_violation_by_district()", ()))


if __name__ == "__main__":
    unittest.main()
