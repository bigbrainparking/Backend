from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Role = Literal["admin", "officer", "viewer"]


class LoginRequest(BaseModel):
    login_id: str = Field(min_length=1, max_length=30, examples=["admin"])
    password: str = Field(min_length=1, max_length=200)


class CurrentUser(BaseModel):
    """토큰에 담기는 사용자 정보."""

    user_id: int
    login_id: str
    name: str | None = None
    role: Role
    org_id: int | None = None


class LoginUser(CurrentUser):
    org_name: str | None = None
    must_change_password: bool


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="토큰 유효 시간(초)")
    user: LoginUser


class LoginResult(BaseModel):
    """DB 함수 api_login 이 돌려주는 1행."""

    result: Literal["ok", "wrong_password", "no_user", "locked", "inactive"]
    user_id: int | None = None
    login_id: str | None = None
    name: str | None = None
    role: Role | None = None
    org_id: int | None = None
    org_name: str | None = None
    must_change_password: bool | None = None
    locked_until: datetime | None = None


class PasswordChangeRequest(BaseModel):
    old_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=8, max_length=200, description="8자 이상")
