from datetime import date

from fastapi import APIRouter, Query

from schemas.festivals import Festival
from services.festivals import list_festivals

router = APIRouter(tags=["축제"])


@router.get(
    "/api/festivals",
    response_model=list[Festival],
    summary="축제 목록 조회",
    description="PostgreSQL api_festival_list 함수에서 축제를 조회합니다. today를 생략하면 DB의 서울 기준 오늘 날짜로 상태를 계산합니다. has_data는 분석용 더미 기록의 존재 여부입니다.",
    responses={503: {"description": "DB 연결 실패"}},
)
def get_festivals(today: date | None = Query(default=None, description="축제 상태 계산 기준 날짜 (YYYY-MM-DD)")) -> list[Festival]:
    return list_festivals(today)
