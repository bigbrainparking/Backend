from datetime import date, datetime

from pydantic import BaseModel, Field


class Zone(BaseModel):
    """⑳ 관리 구역 한 곳 (api_festival_zones). 확인 우선순위 높은 순."""

    lot_id: int
    name: str | None
    category: str | None
    district: str | None
    distance_m: int | None
    disabled_spaces: int | None
    disabled_estimated: bool | None = Field(description="true 면 총면수 3% 추정치")
    disabled_occupied: int | None
    disabled_free: int | None
    disabled_demand: int | None
    additional_needed: int | None
    status: str = Field(description="부족 / 혼잡 / 여유 / 정보없음 (지도 색과 같음)")
    observed_at: datetime | None
    violations_today: int
    unconfirmed: int = Field(description="오늘 위반 의심 중 미처리")
    in_progress: int = Field(description="오늘 위반 의심 중 확인중")
    recent_30min: bool
    priority: int = Field(description="확인 우선순위 점수 (클수록 먼저)")
    devices: int
    devices_issue: int
    lat: float | None
    lon: float | None


class Detection(BaseModel):
    """㉑ 위반 의심 한 건 (api_festival_detections). 최근 것부터."""

    violation_id: int
    number: int = Field(description="그날 시각 순서 번호 (프론트 '탐지 #N')")
    detected_at: datetime
    detected_time: str = Field(description="HH:MI (한국 시각)")
    lot_id: int
    lot_name: str | None
    slot_no: int | None
    device_id: str | None
    violation_type: str
    confidence: int | None = Field(description="AI 신뢰도(%). 단속원 등록이면 null")
    status: str
    plate_number: str | None
    detected_by: str
    image_path: str | None
    video_path: str | None
    ended_at: datetime | None
    ongoing: bool
    duration_min: int | None
    handled_at: datetime | None
    handle_memo: str | None


class ShortageDay(BaseModel):
    """⑦ 반경 전체 하루별 합계 (festival_shortage)."""

    day: date
    peak_hour: int
    lots: int
    capacity: int
    peak_demand: int
    additional_needed: int


class ShortageLot(BaseModel):
    """⑦ 주차장별 추가 필요 면수 (api_festival_shortage_lots). 모자란 곳만, 많이 모자란 순."""

    lot_id: int
    name: str | None
    category: str | None
    distance_m: int | None
    disabled_spaces: int | None
    disabled_estimated: bool | None
    peak_demand: int | None
    additional_needed: int
    short_hours: int = Field(description="축제 기간 중 모자랐던 시간 수")
    peak_at: datetime | None
    lat: float | None
    lon: float | None


class Shortage(BaseModel):
    total_by_day: list[ShortageDay]
    lots: list[ShortageLot]
