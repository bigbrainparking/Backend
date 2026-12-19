from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from schemas.auth import CurrentUser
from schemas.prep import ChecklistItem, ChecklistResult, ChecklistUpdate, Device, PastCount
from security import LoginRequired, require_roles
from services import prep as service
from services.festival_ops import festival_exists

router = APIRouter(tags=["사전 준비 · 장비"])

FESTIVAL_NOT_FOUND = "축제를 찾을 수 없습니다."
CanEdit = Annotated[CurrentUser, Depends(require_roles("admin", "officer"))]
FestivalIdPath = Path(ge=1, description="축제 번호. 시연: 23")
RadiusQuery = Query(default=500, ge=1, le=2000, description="축제장 반경(m). 기본·시연 500")
AtQuery = Query(default=None, description="기준 시각 (ISO 8601). 생략하면 지금. 시연: 2026-12-24T18:00:00+09:00")
ERRORS = {401: {"description": "로그인 필요"}, 404: {"description": "없는 축제"}}


def _check_festival(festival_id: int) -> None:
    if not festival_exists(festival_id):
        raise HTTPException(404, FESTIVAL_NOT_FOUND)


@router.get(
    "/api/admin/festivals/{festival_id}/checklist",
    response_model=list[ChecklistItem],
    summary="㉖ 사전 준비 체크리스트 🔒",
    description="DB 함수 api_festival_checklist. 항상 6줄. 서버에 저장돼서 다른 공무원도 같은 상태를 봅니다.",
    responses=ERRORS,
)
def get_checklist(_user: LoginRequired, festival_id: int = FestivalIdPath) -> list[ChecklistItem]:
    _check_festival(festival_id)
    return service.get_checklist(festival_id)


@router.put(
    "/api/admin/festivals/{festival_id}/checklist/{item_no}",
    response_model=ChecklistResult,
    summary="㉖ 체크 / 체크 해제 🔒",
    description="DB 함수 api_festival_checklist_set. body {\"checked\": true}. 체크한 사람은 로그인한 사용자. viewer 는 403.",
    responses={**ERRORS, 400: {"description": "없는 항목 번호"}, 403: {"description": "조회 전용(viewer) 계정"}},
)
def set_checklist(body: ChecklistUpdate, user: CanEdit, festival_id: int = FestivalIdPath,
                  item_no: int = Path(ge=1, description="항목 번호 1~6")) -> ChecklistResult:
    result = service.set_checklist(festival_id, item_no, body.checked, user.user_id)
    if result is None:
        raise HTTPException(404, FESTIVAL_NOT_FOUND)
    return result


@router.get(
    "/api/admin/festivals/{festival_id}/past-counts",
    response_model=list[PastCount],
    summary="㉗ 지난 회차 위반 수 (더미) 🔒",
    description="DB 함수 api_festival_past_counts. ⚠️ 작년에도 같은 날짜에 열렸다고 가정한 더미 (is_dummy 항상 true). 많은 순.",
    responses=ERRORS,
)
def get_past_counts(_user: LoginRequired, festival_id: int = FestivalIdPath,
                    radius: int = RadiusQuery) -> list[PastCount]:
    _check_festival(festival_id)
    return service.get_past_counts(festival_id, radius)


@router.get(
    "/api/admin/devices",
    response_model=list[Device],
    summary="㉕ 장비 목록 (더미) 🔒",
    description="DB 함수 api_device_list. festivalId 생략하면 전체. ⚠️ 더미, is_real=true 인 CAM-0066 한 대만 실제 AI 카메라.",
    responses={401: {"description": "로그인 필요"}},
)
def list_devices(
    _user: LoginRequired,
    festival_id: int | None = Query(default=None, alias="festivalId", description="주면 그 축제 반경 안만"),
    at: datetime | None = AtQuery,
    radius: int = RadiusQuery,
) -> list[Device]:
    return service.list_devices(festival_id, at, radius)


@router.get(
    "/api/admin/devices/{device_id}",
    response_model=Device,
    summary="㉕ 장비 상세 🔒",
    responses={401: {"description": "로그인 필요"}, 404: {"description": "없는 장비"}},
)
def get_device(_user: LoginRequired, device_id: str = Path(max_length=50, description="예: CAM-0066"),
               at: datetime | None = AtQuery) -> Device:
    device = service.get_device(device_id, at)
    if device is None:
        raise HTTPException(404, "장비를 찾을 수 없습니다.")
    return device
