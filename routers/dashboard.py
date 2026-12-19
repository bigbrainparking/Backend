from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Path, Query

from schemas.dashboard import DataInfo, FestivalKpi
from security import LoginRequired
from services.dashboard import get_data_info, get_festival_kpi, get_festival_map

router = APIRouter(tags=["대시보드"])

FESTIVAL_NOT_FOUND = "축제를 찾을 수 없습니다."

AtQuery = Query(
    default=None,
    description="기준 시각 (ISO 8601, 예: 2026-12-24T18:00:00+09:00). 생략하면 현재 시각. 더미 데이터는 2026-09-01 ~ 2027-01-31 만 있음",
)
RadiusQuery = Query(default=1000, ge=1, le=2000, description="축제장 반경 (m). 기본 1000, 최대 2000")
FestivalIdPath = Path(description="축제 번호 (/api/festivals 의 festival_id)")


@router.get(
    "/api/admin/festivals/{festival_id}/kpi",
    response_model=FestivalKpi,
    summary="② 상단 숫자 카드 🔒",
    description=(
        "DB 함수 api_festival_kpi. 장애인면 수·사용·부족, 일반면 점유율, 오늘 위반 건수를 돌려줍니다. "
        "기준 시각 이전 1시간 안에 기록이 없으면 숫자와 observed_at 이 null 입니다. "
        "🔒 로그인 필요 (Authorization: Bearer 토큰)."
    ),
    responses={401: {"description": "로그인 필요"}, 404: {"description": "없는 축제"}, 503: {"description": "DB 연결 실패"}},
)
def festival_kpi(
    _user: LoginRequired,
    festival_id: int = FestivalIdPath,
    at: datetime | None = AtQuery,
    radius: int = RadiusQuery,
) -> FestivalKpi:
    kpi = get_festival_kpi(festival_id, at, radius)
    if kpi is None:
        raise HTTPException(status_code=404, detail=FESTIVAL_NOT_FOUND)
    return kpi


@router.get(
    "/api/festivals/{festival_id}/map",
    summary="③ 지도 (GeoJSON)",
    description=(
        "DB 함수 api_festival_map 결과(GeoJSON FeatureCollection)를 그대로 돌려줍니다. "
        "coordinates 는 [경도, 위도] 순서입니다. 차량번호가 없어 대민 페이지에서도 쓸 수 있습니다."
    ),
    responses={404: {"description": "없는 축제"}, 503: {"description": "DB 연결 실패"}},
)
def festival_map(
    festival_id: int = FestivalIdPath,
    at: datetime | None = AtQuery,
    radius: int = RadiusQuery,
) -> dict[str, Any]:
    geo = get_festival_map(festival_id, at, radius)
    if geo is None:
        raise HTTPException(status_code=404, detail=FESTIVAL_NOT_FOUND)
    return geo


@router.get(
    "/api/data-info",
    response_model=DataInfo,
    summary="⑲ 데이터 기간·건수",
    description="DB 함수 api_data_info. 점유 데이터가 있는 기간, 위반·축제·주차장 수. 약 0.2초 걸리므로 화면을 열 때 한 번만 부르세요.",
    responses={503: {"description": "DB 연결 실패"}},
)
def data_info() -> DataInfo:
    return get_data_info()
