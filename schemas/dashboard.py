from datetime import datetime

from pydantic import BaseModel


class FestivalKpi(BaseModel):
    """② 상단 숫자 카드 (DB 함수 api_festival_kpi).

    기준 시각 이전 1시간 안에 점유 기록이 없으면 숫자 필드와 observed_at 이 null 이다.
    """

    festival_id: int
    name: str
    observed_at: datetime | None
    phase: str
    lots: int
    lots_with_data: int | None
    disabled_capacity: int | None
    disabled_occupied: int | None
    disabled_free: int | None
    disabled_demand: int | None
    additional_needed: int | None
    avg_general_occupancy: float | None
    violations_today: int
    violations_unhandled: int


class DataInfo(BaseModel):
    """⑲ 데이터 기간·건수 (DB 함수 api_data_info)."""

    server_time: datetime
    occupancy_from: datetime | None
    occupancy_to: datetime | None
    occupancy_rows: int
    real_occupancy_last: datetime | None
    violations_total: int
    violations_ai: int
    violations_officer: int
    ai_violation_last: datetime | None
    festivals: int
    parking_lots: int
    disabled_spaces: int
