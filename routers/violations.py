from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from schemas.auth import CurrentUser
from schemas.violations import (MemoCreate, MemoResult, StatusResult, StatusUpdate, ViolationDetail,
                                ViolationListItem, ViolationLog, ViolationStatus)
from security import ClientIp, LoginRequired, require_roles
from services import audit
from services import violations as service

router = APIRouter(tags=["위반"])

NOT_FOUND = "위반 기록을 찾을 수 없습니다."
# 조회는 로그인한 누구나, 처리·메모는 viewer(조회 전용) 빼고
CanHandle = Annotated[CurrentUser, Depends(require_roles("admin", "officer"))]
ViolationIdPath = Path(ge=1, description="위반 번호 (violation_id)")
ERRORS = {401: {"description": "로그인 필요"}, 404: {"description": "없는 위반 번호"}}


@router.get(
    "/api/admin/violations",
    response_model=list[ViolationListItem],
    summary="⑨ 위반 목록 / 실시간 피드 🔒",
    description=(
        "DB 함수 api_violation_list. 최신순. "
        "실시간 피드는 to=지금(시연 땐 2026-12-24T18:00:00+09:00), status=미처리 로 10초마다 다시 부르면 됩니다. "
        "차량번호가 들어 있어 로그인 필요."
    ),
    responses={401: {"description": "로그인 필요"}},
)
def list_violations(
    user: LoginRequired,
    ip: ClientIp,
    festival_id: int | None = Query(default=None, alias="festivalId", description="주면 그 축제 반경 안만"),
    start: datetime | None = Query(default=None, alias="from", description="시작 시각 (ISO 8601)"),
    end: datetime | None = Query(default=None, alias="to", description="끝 시각 (ISO 8601). ongoing 판단 기준"),
    status: ViolationStatus | None = Query(default=None, description="상태로 거르기 (생략하면 전체)"),
    radius: int = Query(default=1000, ge=1, le=2000, description="festivalId 있을 때 반경(m). 시연 기준 500"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ViolationListItem]:
    rows = service.list_violations(festival_id, start, end, status, radius, limit, offset)
    audit.record_view(user.user_id, "위반 목록 조회", ip)
    return rows


@router.get(
    "/api/admin/violations/{violation_id}",
    response_model=ViolationDetail,
    summary="⑪-2 위반 상세 🔒",
    description="DB 함수 api_violation_detail. 증거 사진·영상 경로, 처리자, 가장 가까운 축제까지 한 번에.",
    responses=ERRORS,
)
def get_violation(user: LoginRequired, ip: ClientIp, violation_id: int = ViolationIdPath) -> ViolationDetail:
    detail = service.get_violation(violation_id)
    if detail is None:
        raise HTTPException(404, NOT_FOUND)
    audit.record_view(user.user_id, "위반 상세 조회", ip, "violation", str(violation_id))
    return detail


@router.patch(
    "/api/admin/violations/{violation_id}",
    response_model=StatusResult,
    summary="⑪ 위반 처리 (상태 변경) 🔒",
    description=(
        "DB 함수 api_violation_set_status. 처리자는 로그인한 사람으로 자동 기록되고, 처리 기록(㉒)에도 한 줄 남습니다. "
        "상태: 확인중 / 정상이용 / 계도 / 과태료부과 / 오탐, 되돌리기는 미처리. viewer 계정은 403."
    ),
    responses={**ERRORS, 403: {"description": "조회 전용(viewer) 계정"}, 422: {"description": "허용 안 되는 상태값"}},
)
def set_status(body: StatusUpdate, user: CanHandle, violation_id: int = ViolationIdPath) -> StatusResult:
    result = service.set_status(violation_id, body.status, user.user_id, body.memo)
    if result is None:
        raise HTTPException(404, NOT_FOUND)
    return result


@router.get(
    "/api/admin/violations/{violation_id}/logs",
    response_model=list[ViolationLog],
    summary="㉒ 처리 기록 🔒",
    description="DB 함수 api_violation_log. 기록된 순서 (AI 탐지 → 현장 확인 시작 → 확인 완료 …).",
    responses=ERRORS,
)
def list_logs(_user: LoginRequired, violation_id: int = ViolationIdPath) -> list[ViolationLog]:
    logs = service.list_logs(violation_id)
    if not logs and not service.violation_exists(violation_id):
        raise HTTPException(404, NOT_FOUND)
    return logs


@router.post(
    "/api/admin/violations/{violation_id}/logs",
    response_model=MemoResult,
    status_code=201,
    summary="㉒ 메모 남기기 🔒",
    description="DB 함수 api_violation_add_memo. 상태는 그대로 두고 메모만 기록합니다. viewer 계정은 403.",
    responses={**ERRORS, 403: {"description": "조회 전용(viewer) 계정"}},
)
def add_memo(body: MemoCreate, user: CanHandle, violation_id: int = ViolationIdPath) -> MemoResult:
    if not body.memo.strip():
        raise HTTPException(400, "메모 내용이 비어 있습니다.")
    result = service.add_memo(violation_id, user.user_id, body.memo)
    if result is None:
        raise HTTPException(404, NOT_FOUND)
    return result
