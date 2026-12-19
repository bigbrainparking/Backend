from datetime import date, datetime

from pydantic import BaseModel, Field


class ChecklistItem(BaseModel):
    """㉖ 사전 준비 체크리스트 한 줄 (api_festival_checklist). 항상 6줄."""

    item_no: int
    label: str
    checked: bool
    checked_by: int | None
    checked_by_name: str | None
    checked_at: datetime | None


class ChecklistUpdate(BaseModel):
    checked: bool = Field(examples=[True])


class ChecklistResult(BaseModel):
    item_no: int
    checked: bool
    checked_by: int | None
    checked_at: datetime | None


class PastCount(BaseModel):
    """㉗ 지난 회차 위반 수 (api_festival_past_counts). ⚠️ 더미."""

    lot_id: int
    name: str | None
    distance_m: int | None
    disabled_spaces: int | None
    past_count: int
    past_start: date | None
    past_end: date | None
    is_dummy: bool


class Device(BaseModel):
    """㉕ 장비 (api_device_list). ⚠️ 더미, CAM-0066 한 대만 실제 AI 카메라."""

    device_id: str
    device_type: str | None
    installed_on: date | None
    is_real: bool
    memo: str | None
    lot_id: int | None
    lot_name: str | None
    district: str | None
    distance_m: int | None
    status: str | None = Field(description="ok 정상 / warn 확인 필요 / unk 미확인 / null 설치 전")
    last_received_at: datetime | None
    hourly_statuses: list[str | None] | None = Field(description="최근 6시간, 오래된 → 최근")
    lat: float | None
    lon: float | None
