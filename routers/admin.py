from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from schemas.admin import (Activity, CreatedOrg, CreatedUser, LoginLog, Notification, Org, OrgCreate, PasswordReset,
                           ReadResult, UnreadCount, User, UserCreate, UserUpdate)
from schemas.auth import CurrentUser
from security import AdminOnly, ClientIp, LoginRequired, require_roles
from services import admin as service
from services import audit

router = APIRouter()

USER_NOT_FOUND = "사용자를 찾을 수 없습니다."
CanHandle = Annotated[CurrentUser, Depends(require_roles("admin", "officer"))]
ADMIN_ERRORS = {401: {"description": "로그인 필요"}, 403: {"description": "admin 만 가능"}}


# =========================== ⑭ 계정 관리 (admin 만) ===========================
@router.get("/api/admin/users", response_model=list[User], tags=["계정 관리 (admin)"],
            summary="⑭ 계정 목록 🔒admin", description="DB 함수 api_user_list. 비밀번호 해시는 나오지 않습니다.",
            responses=ADMIN_ERRORS)
def list_users(admin: AdminOnly, ip: ClientIp) -> list[User]:
    users = service.list_users()
    audit.record_view(admin.user_id, "계정 목록 조회", ip)
    return users


@router.post("/api/admin/users", response_model=CreatedUser, status_code=201, tags=["계정 관리 (admin)"],
             summary="⑭ 계정 만들기 🔒admin",
             description="DB 함수 api_user_create. 임시 비밀번호로 만들어지고, 첫 로그인 때 must_change_password=true. 이미 있는 아이디면 409.",
             responses={**ADMIN_ERRORS, 409: {"description": "이미 있는 아이디"}, 400: {"description": "잘못된 값"}})
def create_user(body: UserCreate, admin: AdminOnly, ip: ClientIp) -> CreatedUser:
    user_id = service.create_user(body.login_id, body.temp_password, body.name, body.role, body.org_id,
                                  body.email, body.phone, actor=(admin.user_id, ip))
    return CreatedUser(user_id=user_id)


# DB api_user_update 약속: null = 안 바꿈, email·phone 은 '' / org_id 는 0 이면 비우기 (DB 12_user_update_clear.sql)
_CLEAR_VALUE = {"email": "", "phone": "", "org_id": 0}


def _to_db_changes(body: UserUpdate) -> dict:
    """보낸 항목만 꺼내고, 비울 수 있는 칸에 보낸 null 은 DB 의 '비우기' 값으로 바꾼다."""
    changes = {}
    for key, value in body.model_dump(exclude_unset=True).items():
        if value is None:
            if key not in _CLEAR_VALUE:
                continue
            value = _CLEAR_VALUE[key]
        changes[key] = value
    return changes


@router.patch("/api/admin/users/{user_id}", tags=["계정 관리 (admin)"],
              summary="⑭ 계정 정보 바꾸기 🔒admin",
              description=("DB 함수 api_user_update. 바꿀 항목만 보내세요. 보내지 않은 항목은 그대로. "
                           "email·phone·org_id 를 null 로 보내면 비웁니다 (name·role·is_active 의 null 은 무시). "
                           "is_active=false 면 비활성화. 자기 자신은 비활성화·권한 낮추기 불가."),
              responses={**ADMIN_ERRORS, 404: {"description": "없는 사용자"}, 400: {"description": "잘못된 값"}})
def update_user(body: UserUpdate, admin: AdminOnly, ip: ClientIp, user_id: int = Path(ge=1)) -> dict[str, str]:
    changes = _to_db_changes(body)
    if not changes:
        raise HTTPException(400, "바꿀 항목이 없습니다.")
    if user_id == admin.user_id and (changes.get("is_active") is False or changes.get("role", "admin") != "admin"):
        raise HTTPException(400, "자기 계정은 비활성화하거나 권한을 낮출 수 없습니다.")
    if not service.update_user(user_id, changes, actor=(admin.user_id, ip)):
        raise HTTPException(404, USER_NOT_FOUND)
    return {"status": "ok"}


@router.post("/api/admin/users/{user_id}/reset-password", tags=["계정 관리 (admin)"],
             summary="⑭ 비밀번호 초기화 🔒admin",
             description="DB 함수 api_user_reset_password. 임시 비밀번호로 바꾸고 잠금도 풀어 줍니다. 다음 로그인 때 변경하게 됩니다.",
             responses={**ADMIN_ERRORS, 404: {"description": "없는 사용자"}})
def reset_password(body: PasswordReset, admin: AdminOnly, ip: ClientIp, user_id: int = Path(ge=1)) -> dict[str, str]:
    if not service.reset_password(user_id, body.temp_password, actor=(admin.user_id, ip)):
        raise HTTPException(404, USER_NOT_FOUND)
    return {"status": "ok"}


@router.get("/api/admin/orgs", response_model=list[Org], tags=["계정 관리 (admin)"],
            summary="⑭-2 기관 목록 🔒admin", responses=ADMIN_ERRORS)
def list_orgs(_admin: AdminOnly) -> list[Org]:
    return service.list_orgs()


@router.post("/api/admin/orgs", response_model=CreatedOrg, status_code=201, tags=["계정 관리 (admin)"],
             summary="⑭-2 기관 만들기 🔒admin", responses=ADMIN_ERRORS)
def create_org(body: OrgCreate, _admin: AdminOnly) -> CreatedOrg:
    return CreatedOrg(org_id=service.create_org(body.name, body.district))


@router.get("/api/admin/login-logs", response_model=list[LoginLog], tags=["계정 관리 (admin)"],
            summary="⑭-2 로그인 기록 🔒admin", description="DB 함수 api_login_log. 최신순. userId 생략하면 전체.",
            responses=ADMIN_ERRORS)
def list_login_logs(
    _admin: AdminOnly,
    user_id: int | None = Query(default=None, alias="userId"),
    limit: int = Query(default=100, ge=1, le=1000),
) -> list[LoginLog]:
    return service.list_login_logs(user_id, limit)


@router.get("/api/admin/activity-logs", response_model=list[Activity], tags=["계정 관리 (admin)"],
            summary="활동 기록 (누가 무엇을 봤는지) 🔒admin",
            description=("DB 함수 api_activity_list. 로그인, 위반 처리, 차량번호·증거 파일 조회, 계정 변경을 최신순으로. "
                         "userId 를 생략하면 전체, 기간을 생략하면 최근 30일. 같은 사람이 같은 것을 10분 안에 또 보면 한 줄만 남습니다."),
            responses=ADMIN_ERRORS)
def list_activities(
    _admin: AdminOnly,
    user_id: int | None = Query(default=None, alias="userId"),
    start: datetime | None = Query(default=None, alias="from", description="시작 시각 (ISO 8601)"),
    end: datetime | None = Query(default=None, alias="to", description="끝 시각 (ISO 8601)"),
    limit: int = Query(default=200, ge=1, le=1000),
) -> list[Activity]:
    return audit.list_activities(user_id, start, end, limit)


# =========================== ⑮ 알림 ===========================
@router.get("/api/admin/notifications/unread-count", response_model=UnreadCount, tags=["알림"],
            summary="⑮ 안 읽은 알림 수 (종 배지) 🔒",
            description="DB 함수 api_notification_unread_count. 가벼워서 10~30초마다 불러도 됩니다.",
            responses={401: {"description": "로그인 필요"}})
def unread_count(_user: LoginRequired) -> UnreadCount:
    return UnreadCount(count=service.unread_count())


@router.get("/api/admin/notifications", response_model=list[Notification], tags=["알림"],
            summary="⑮ 알림 목록 🔒", description="DB 함수 api_notification_list. 최신순. 위반 알림은 AI·단속원이 위반을 등록하면 자동으로 생깁니다.",
            responses={401: {"description": "로그인 필요"}})
def list_notifications(
    _user: LoginRequired,
    unread_only: bool = Query(default=False, alias="unreadOnly"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[Notification]:
    return service.list_notifications(unread_only, limit, offset)


@router.patch("/api/admin/notifications/read-all", response_model=ReadResult, tags=["알림"],
              summary="⑮ 전부 읽음 🔒", description="안 읽은 알림을 전부 읽음으로. viewer 는 403.",
              responses={401: {"description": "로그인 필요"}, 403: {"description": "조회 전용(viewer) 계정"}})
def read_all(user: CanHandle) -> ReadResult:
    return ReadResult(updated=service.mark_read(None, user.user_id))


@router.patch("/api/admin/notifications/{notification_id}/read", response_model=ReadResult, tags=["알림"],
              summary="⑮ 하나 읽음 🔒", description="DB 함수 api_notification_read. 읽은 사람이 기록됩니다. 이미 읽었거나 없는 번호면 updated=0. viewer 는 403.",
              responses={401: {"description": "로그인 필요"}, 403: {"description": "조회 전용(viewer) 계정"}})
def read_one(user: CanHandle, notification_id: int = Path(ge=1)) -> ReadResult:
    return ReadResult(updated=service.mark_read(notification_id, user.user_id))
