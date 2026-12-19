from datetime import date

from pydantic import BaseModel, Field


class PhaseCompare(BaseModel):
    """④ 전·중·후 비교 (api_festival_phase_compare). 항상 3줄: 전, 중, 후."""

    phase: str
    phase_start: date
    phase_end: date
    days: int = Field(description="점유 기록이 있는 날 수. 0 이면 데이터 없음(나머지 null)")
    avg_general_occupancy: float | None
    avg_disabled_occupancy: float | None
    disabled_capacity: int | None
    peak_disabled_demand: int | None
    peak_additional_needed: int | None
    violations: int | None
    violations_per_day: float | None


class HourlyRow(BaseModel):
    """⑤ 시간대별 (api_festival_hourly). 72줄 = 전·중·후 × 0~23시."""

    phase: str
    hour: int
    avg_general_occupancy: float | None
    avg_disabled_occupancy: float | None
    avg_disabled_demand: float | None
    disabled_capacity: int | None
    avg_additional_needed: float | None
    violations_per_day: float | None


class DailyRow(BaseModel):
    """⑥ 날짜별 추이 (api_festival_daily). 시작 7일 전 ~ 끝난 7일 후, 하루 1줄."""

    day: date
    phase: str
    avg_general_occupancy: float | None
    disabled_capacity: int | None
    peak_disabled_demand: int | None
    peak_hour: int | None
    additional_needed: int | None
    violations: int | None


class ViolationTop(BaseModel):
    """⑧ 위반 많은 주차장 TOP N (api_festival_violation_top)."""

    rank: int
    lot_id: int
    name: str | None
    district: str | None
    distance_m: int | None
    disabled_spaces: int | None
    violations: int
    unhandled: int
    top_type: str | None
    lat: float | None
    lon: float | None


class KpiDaily(BaseModel):
    """⑯ 일별 KPI 표 (api_kpi_daily). 위반 없는 날도 0 으로 한 줄."""

    day: date
    violations: int
    no_sign: int
    sign_misuse: int
    obstruction: int
    unhandled: int
    warned: int
    fined: int
    false_alarm: int
    handled_rate: float | None = Field(description="처리율 % = (정상이용+계도+과태료+오탐) / 전체")
    avg_duration_min: float | None
    in_progress: int
    normal_use: int


class DailySummary(BaseModel):
    """㉓ 일별 요약 (api_festival_daily_summary)."""

    day: date
    total: int
    unreviewed: int
    in_progress: int
    completed: int
    hourly_counts: list[int] = Field(description="0~23시 24칸. 프론트 09~22시는 [9:23]")
    zone_counts: dict[str, int] = Field(description='{"주차장번호": 건수}')


class DistrictTotal(BaseModel):
    """㉔ 지역(구)별 합계 (api_violation_by_district). 항상 5줄."""

    district: str
    total: int
    unreviewed: int
    in_progress: int
    completed: int
