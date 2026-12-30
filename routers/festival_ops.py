from datetime import date, datetime

from fastapi import APIRouter, HTTPException, Path, Query

from schemas.festival_ops import Detection, Shortage, Zone
from security import ClientIp, LoginRequired
from services import audit
from services import festival_ops as service

router = APIRouter(tags=["축제 관제"])

FESTIVAL_NOT_FOUND = "축제를 찾을 수 없습니다."
FestivalIdPath = Path(ge=1, description="축제 번호 (/api/festivals 의 festival_id). 시연: 23")
AtQuery = Query(default=None, description="기준 시각 (ISO 8601). 생략하면 지금. 시연: 2026-12-24T18:00:00+09:00")
RadiusQuery = Query(default=500, ge=1, le=2000, description="축제장 반경(m). 기본·시연 500")
ERRORS = {401: {"description": "로그인 필요"}, 404: {"description": "없는 축제"}}


def _check_festival(festival_id: int) -> None:
    if not service.festival_exists(festival_id):
        raise HTTPException(404, FESTIVAL_NOT_FOUND)


@router.get(
    "/api/admin/festivals/{festival_id}/zones",
    response_model=list[Zone],
    summary="⑳ 관리 구역 목록 🔒",
    description=(
        "DB 함수 api_festival_zones. 반경 안 주차장 전체를 확인 우선순위 높은 순으로 돌려줍니다. "
        "priority = 미처리×3 + 확인중×1 + 최근 30분 탐지면 2. 외곽 축제는 빈 목록 []."
    ),
    responses=ERRORS,
)
def list_zones(_user: LoginRequired, festival_id: int = FestivalIdPath, at: datetime | None = AtQuery,
               radius: int = RadiusQuery) -> list[Zone]:
    _check_festival(festival_id)
    return service.list_zones(festival_id, at, radius)


@router.get(
    "/api/admin/festivals/{festival_id}/detections",
    response_model=list[Detection],
    summary="㉑ 위반 의심 목록 (하루) 🔒",
    description=(
        "DB 함수 api_festival_detections. 그날 0시 ~ at 까지, 최근 것부터. "
        "day 를 생략하면 at(없으면 지금)의 한국 날짜. 상태 변경은 ⑪ PATCH /api/admin/violations/{id}."
    ),
    responses=ERRORS,
)
def list_detections(
    user: LoginRequired,
    ip: ClientIp,
    festival_id: int = FestivalIdPath,
    day: date | None = Query(default=None, description="날짜 (YYYY-MM-DD). 시연: 2026-12-24"),
    at: datetime | None = AtQuery,
    radius: int = RadiusQuery,
) -> list[Detection]:
    _check_festival(festival_id)
    rows = service.list_detections(festival_id, day, at, radius)
    audit.record_view(user.user_id, "위반 목록 조회", ip)
    return rows


@router.get(
    "/api/admin/festivals/{festival_id}/shortage",
    response_model=Shortage,
    summary="⑦ 추가 필요 장애인면 🔒",
    description=(
        "축제 기간 동안 장애인면이 몇 면 더 필요했는지. "
        "total_by_day = 반경 전체 하루별 합계(festival_shortage), lots = 주차장별(api_festival_shortage_lots, 모자란 곳만). "
        "축제 기간 전체를 계산해서 느릴 수 있으니 화면 열 때 한 번만 부르세요."
    ),
    responses=ERRORS,
)
def get_shortage(_user: LoginRequired, festival_id: int = FestivalIdPath, radius: int = RadiusQuery) -> Shortage:
    _check_festival(festival_id)
    return service.get_shortage(festival_id, radius)
