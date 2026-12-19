from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException, Path, Query

from schemas.stats import (DailyRow, DailySummary, DistrictTotal, HourlyRow, KpiDaily, PhaseCompare,
                           ViolationTop)
from security import LoginRequired
from services import stats as service
from services.festival_ops import festival_exists

router = APIRouter(tags=["통계 · 보고서"])

FESTIVAL_NOT_FOUND = "축제를 찾을 수 없습니다."
FestivalIdPath = Path(ge=1, description="축제 번호. 시연: 23")
RadiusQuery = Query(default=500, ge=1, le=2000, description="축제장 반경(m). 기본·시연 500")
FromQuery = Query(default=None, alias="from", description="시작 날짜 (YYYY-MM-DD)")
ToQuery = Query(default=None, alias="to", description="끝 날짜 (YYYY-MM-DD)")
ERRORS = {401: {"description": "로그인 필요"}, 404: {"description": "없는 축제"}}


def _check_festival(festival_id: int) -> None:
    if not festival_exists(festival_id):
        raise HTTPException(404, FESTIVAL_NOT_FOUND)


def _check_range(start: date | None, end: date | None) -> None:
    if start and end and start > end:
        raise HTTPException(400, "시작 날짜가 끝 날짜보다 늦습니다.")


@router.get("/api/admin/festivals/{festival_id}/phases", response_model=list[PhaseCompare],
            summary="④ 전·중·후 비교 🔒",
            description="DB 함수 api_festival_phase_compare. 항상 3줄(전·중·후). 기간 길이가 달라 위반은 violations_per_day 로 비교하세요.",
            responses=ERRORS)
def phases(_user: LoginRequired, festival_id: int = FestivalIdPath, radius: int = RadiusQuery) -> list[PhaseCompare]:
    _check_festival(festival_id)
    return service.phase_compare(festival_id, radius)


@router.get("/api/admin/festivals/{festival_id}/hourly", response_model=list[HourlyRow],
            summary="⑤ 시간대별 차트 🔒",
            description="DB 함수 api_festival_hourly. 72줄 = 전·중·후 × 0~23시. x축 hour, 선 3개 phase.",
            responses=ERRORS)
def hourly(_user: LoginRequired, festival_id: int = FestivalIdPath, radius: int = RadiusQuery) -> list[HourlyRow]:
    _check_festival(festival_id)
    return service.hourly(festival_id, radius)


@router.get("/api/admin/festivals/{festival_id}/daily", response_model=list[DailyRow],
            summary="⑥ 날짜별 추이 🔒",
            description="DB 함수 api_festival_daily. 시작 7일 전 ~ 끝난 7일 후, 하루 1줄.",
            responses=ERRORS)
def daily(_user: LoginRequired, festival_id: int = FestivalIdPath, radius: int = RadiusQuery) -> list[DailyRow]:
    _check_festival(festival_id)
    return service.daily(festival_id, radius)


@router.get("/api/admin/festivals/{festival_id}/violations/top", response_model=list[ViolationTop],
            summary="⑧ 위반 많은 주차장 TOP N 🔒",
            description="DB 함수 api_festival_violation_top. phase=all 이면 전·중·후 전체.",
            responses=ERRORS)
def violation_top(
    _user: LoginRequired,
    festival_id: int = FestivalIdPath,
    phase: Literal["전", "중", "후", "all"] = Query(default="중"),
    radius: int = RadiusQuery,
    limit: int = Query(default=10, ge=1, le=100),
) -> list[ViolationTop]:
    _check_festival(festival_id)
    return service.violation_top(festival_id, phase, radius, limit)


@router.get("/api/admin/festivals/{festival_id}/daily-summary", response_model=list[DailySummary],
            summary="㉓ 일별 요약 🔒",
            description="DB 함수 api_festival_daily_summary. 기간 생략 = 축제 기간 전체. hourly_counts 는 0~23시 24칸.",
            responses={**ERRORS, 400: {"description": "from 이 to 보다 늦음"}})
def daily_summary(_user: LoginRequired, festival_id: int = FestivalIdPath, start: date | None = FromQuery,
                  end: date | None = ToQuery, radius: int = RadiusQuery) -> list[DailySummary]:
    _check_range(start, end)
    _check_festival(festival_id)
    return service.daily_summary(festival_id, start, end, radius)


@router.get("/api/admin/kpi/daily", response_model=list[KpiDaily],
            summary="⑯ 일별 KPI 표 🔒",
            description="DB 함수 api_kpi_daily. 기간 생략 = 최근 7일, festivalId 생략 = 전체. 위반 없는 날도 0 으로 한 줄.",
            responses={401: {"description": "로그인 필요"}, 400: {"description": "from 이 to 보다 늦음"}})
def kpi_daily(
    _user: LoginRequired,
    festival_id: int | None = Query(default=None, alias="festivalId", description="주면 그 축제 반경 안만"),
    start: date | None = FromQuery,
    end: date | None = ToQuery,
    radius: int = RadiusQuery,
) -> list[KpiDaily]:
    _check_range(start, end)
    return service.kpi_daily(festival_id, start, end, radius)


@router.get("/api/admin/stats/districts", response_model=list[DistrictTotal],
            summary="㉔ 지역(구)별 합계 🔒",
            description="DB 함수 api_violation_by_district. 기간 생략 = 최근 4주. 항상 5줄(동·서·남·북·광산).",
            responses={401: {"description": "로그인 필요"}, 400: {"description": "from 이 to 보다 늦음"}})
def by_district(_user: LoginRequired, start: date | None = FromQuery, end: date | None = ToQuery) -> list[DistrictTotal]:
    _check_range(start, end)
    return service.by_district(start, end)
