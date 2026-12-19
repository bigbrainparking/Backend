from datetime import date
from typing import Any

from database import fetch_all
from schemas.stats import (DailyRow, DailySummary, DistrictTotal, HourlyRow, KpiDaily, PhaseCompare,
                           ViolationTop)


def _call(function: str, **args: Any) -> list[dict[str, Any]]:
    """값이 None 인 인자는 빼고 이름 붙여 부른다 (p_from => ...). 빠진 인자는 DB 함수 기본값을 쓴다.

    function 과 인자 이름은 이 파일 안에서만 정하는 고정 문자열이고, 값은 전부 %s 로 넘긴다.
    """
    given = {k: v for k, v in args.items() if v is not None}
    placeholders = ", ".join(f"p_{name} => %s" for name in given)
    return fetch_all(f"SELECT * FROM {function}({placeholders})", tuple(given.values()))


def phase_compare(festival_id: int, radius: int) -> list[PhaseCompare]:
    return [PhaseCompare.model_validate(r) for r in _call("api_festival_phase_compare", festival_id=festival_id, radius=radius)]


def hourly(festival_id: int, radius: int) -> list[HourlyRow]:
    return [HourlyRow.model_validate(r) for r in _call("api_festival_hourly", festival_id=festival_id, radius=radius)]


def daily(festival_id: int, radius: int) -> list[DailyRow]:
    return [DailyRow.model_validate(r) for r in _call("api_festival_daily", festival_id=festival_id, radius=radius)]


def violation_top(festival_id: int, phase: str, radius: int, limit: int) -> list[ViolationTop]:
    # phase 'all' 은 DB 에 NULL 로 넘겨야 전·중·후 전체 (이름 붙여 부르면 생략=기본값 '중' 이 되므로 직접 넘김)
    rows = fetch_all("SELECT * FROM api_festival_violation_top(%s, %s, %s, %s)",
                     (festival_id, None if phase == "all" else phase, radius, limit))
    return [ViolationTop.model_validate(r) for r in rows]


def kpi_daily(festival_id: int | None, start: date | None, end: date | None, radius: int) -> list[KpiDaily]:
    rows = _call("api_kpi_daily", festival_id=festival_id, **{"from": start, "to": end}, radius=radius)
    return [KpiDaily.model_validate(r) for r in rows]


def daily_summary(festival_id: int, start: date | None, end: date | None, radius: int) -> list[DailySummary]:
    rows = _call("api_festival_daily_summary", festival_id=festival_id, **{"from": start, "to": end}, radius=radius)
    return [DailySummary.model_validate(r) for r in rows]


def by_district(start: date | None, end: date | None) -> list[DistrictTotal]:
    return [DistrictTotal.model_validate(r) for r in _call("api_violation_by_district", **{"from": start, "to": end})]
