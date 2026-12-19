from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

# DB violation.status 허용값 (09_frontend.sql). 흐름: 미처리 → 확인중 → 정상이용 / 계도 / 과태료부과 / 오탐
ViolationStatus = Literal["미처리", "확인중", "정상이용", "계도", "과태료부과", "오탐"]


class ViolationListItem(BaseModel):
    """⑨ 위반 목록 한 줄 (api_violation_list)."""

    violation_id: int
    detected_at: datetime
    lot_id: int
    lot_name: str | None
    slot_no: int | None
    distance_m: int | None = Field(description="festivalId 를 줬을 때 축제장과의 거리(m)")
    plate_number: str | None
    violation_type: str
    status: str
    detected_by: str = Field(description="dummy / ai / officer")
    image_path: str | None
    lat: float | None
    lon: float | None
    video_path: str | None
    ended_at: datetime | None
    ongoing: bool
    duration_min: int | None


class ViolationDetail(BaseModel):
    """⑪-2 위반 상세 (api_violation_detail)."""

    violation_id: int
    detected_at: datetime
    ended_at: datetime | None
    ongoing: bool
    duration_min: int | None
    violation_type: str
    plate_number: str | None
    detected_by: str
    status: str
    handled_at: datetime | None
    handled_by: int | None
    handled_by_name: str | None
    handle_memo: str | None
    image_path: str | None
    video_path: str | None
    lot_id: int
    lot_name: str | None
    slot_no: int | None
    district: str | None
    category: str | None
    address: str | None
    disabled_spaces: int | None
    lat: float | None
    lon: float | None
    festival_id: int | None
    festival_name: str | None
    festival_distance_m: int | None
    confidence: int | None = Field(default=None, description="AI 신뢰도(%). 단속원 등록이면 null")
    device_id: str | None = Field(default=None, description="탐지 장비 ID. 없으면 null")


class StatusUpdate(BaseModel):
    status: ViolationStatus = Field(examples=["확인중"], description="잘못 눌렀을 땐 미처리 로 되돌리기")
    memo: str | None = Field(default=None, max_length=500, examples=["현장 확인 중"])


class StatusResult(BaseModel):
    """⑪ 처리 결과 (api_violation_set_status)."""

    violation_id: int
    status: str
    handled_at: datetime | None
    handled_by: int | None
    handled_by_name: str | None
    handle_memo: str | None


class ViolationLog(BaseModel):
    """㉒ 처리 기록 한 줄 (api_violation_log)."""

    log_id: int
    at: datetime
    action: str
    status: str | None
    user_id: int | None
    user_name: str | None
    memo: str | None
    is_dummy: bool


class MemoCreate(BaseModel):
    memo: str = Field(min_length=1, max_length=500, examples=["차주와 통화함"])


class MemoResult(BaseModel):
    log_id: int
    at: datetime
    action: str
    user_id: int | None
    memo: str | None
