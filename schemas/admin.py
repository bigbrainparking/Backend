from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from schemas.auth import Role

LoginId = Field(pattern=r"^[A-Za-z0-9_.-]{3,30}$", description="영문·숫자·_.- 3~30자", examples=["officer2"])


# ---------- ⑭ 계정 ----------
class User(BaseModel):
    """api_user_list 한 줄 (비밀번호 해시는 안 나옴)."""

    user_id: int
    login_id: str
    name: str | None
    role: str
    org_id: int | None
    org_name: str | None
    email: str | None
    phone: str | None
    is_active: bool
    locked: bool
    last_login_at: datetime | None
    created_at: datetime | None


class UserCreate(BaseModel):
    login_id: str = LoginId
    temp_password: str = Field(min_length=8, max_length=200, description="임시 비밀번호 8자 이상. 첫 로그인 때 바꾸게 됨")
    name: str = Field(min_length=1, max_length=50)
    role: Role = "officer"
    org_id: int | None = None
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=50)


class UserUpdate(BaseModel):
    """바꿀 항목만 보내기. 보내지 않은 항목은 그대로. email·phone·org_id 는 null 로 보내면 비움."""

    name: str | None = Field(default=None, min_length=1, max_length=50)
    role: Role | None = None
    org_id: int | None = None
    is_active: bool | None = Field(default=None, description="false 면 비활성화 (로그인 불가)")
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=50)


class PasswordReset(BaseModel):
    temp_password: str = Field(min_length=8, max_length=200, description="임시 비밀번호. 잠금도 풀림")


class CreatedUser(BaseModel):
    user_id: int


# ---------- ⑭-2 기관 · 로그인 기록 ----------
class Org(BaseModel):
    org_id: int
    name: str
    district: str | None
    users: int


class OrgCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    district: str | None = Field(default=None, max_length=20)


class CreatedOrg(BaseModel):
    org_id: int


class Activity(BaseModel):
    """api_activity_list 한 줄."""

    at: datetime
    user_id: int | None = Field(description="null = 누가 했는지 모름 (DB 에서 직접 바꾼 경우 등)")
    login_id: str | None
    employee_no: str | None = Field(description="사번")
    action: str
    target_type: str | None = Field(description="violation / media / user")
    target_id: str | None
    ip: str | None
    detail: dict[str, Any] | None


class LoginLog(BaseModel):
    log_id: int
    logged_at: datetime
    login_id: str
    user_name: str | None
    result: str = Field(description="ok / wrong_password / no_user / locked / inactive")
    ip: str | None


# ---------- ⑮ 알림 ----------
class Notification(BaseModel):
    notification_id: int
    type: Literal["violation", "shortage", "system"] | str
    title: str
    body: str | None
    created_at: datetime
    is_read: bool
    read_at: datetime | None
    read_by_name: str | None
    violation_id: int | None
    festival_id: int | None
    lot_id: int | None
    lat: float | None
    lon: float | None


class UnreadCount(BaseModel):
    count: int


class ReadResult(BaseModel):
    updated: int = Field(description="이번에 읽음으로 바뀐 개수 (이미 읽은 것은 0)")
