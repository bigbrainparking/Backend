"""대민용(로그인 없음) API 와 모바일 페이지 띄우기.

- ⑫ GET /api/parking/nearby : DB 함수 api_parking_nearby (차량번호 없음)
- /public/ : Mobile-Frontend 레포의 index.html 을 같은 서버에서 띄움 (같은 주소라 CORS 불필요)
  페이지 폴더는 환경변수 PUBLIC_DIR (기본 /public). docker 는 -v /opt/mobile-frontend:/public:ro
"""
import os
from datetime import datetime
from typing import Any

from fastapi import APIRouter, FastAPI, Query
from starlette.exceptions import HTTPException
from fastapi.staticfiles import StaticFiles

from database import fetch_all

router = APIRouter(tags=["대민"])

NEARBY_SQL = "SELECT * FROM api_parking_nearby(%s, %s, %s, coalesce(%s, now()), %s)"


@router.get(
    "/api/parking/nearby",
    summary="⑫ 내 주변 주차장 (대민)",
    description=(
        "DB 함수 api_parking_nearby. 위치(lat, lon) 반경 안 주차장을 가까운 순으로 돌려줍니다. "
        "disabled_free 는 그 시각 장애인전용 빈자리(기록 없으면 null). 로그인 필요 없음, 차량번호 없음."
    ),
    responses={503: {"description": "DB 연결 실패"}},
)
def parking_nearby(
    lat: float = Query(ge=33, le=39, description="위도 (예: 35.1395)"),
    lon: float = Query(ge=124, le=132, description="경도 (예: 126.9147)"),
    radius: int = Query(default=500, ge=1, le=2000, description="반경 (m). 기본 500, 최대 2000"),
    at: datetime | None = Query(default=None, description="기준 시각 (ISO 8601). 생략하면 현재 시각"),
    limit: int = Query(default=30, ge=1, le=100, description="최대 개수"),
) -> list[dict[str, Any]]:
    return fetch_all(NEARBY_SQL, (lat, lon, radius, at, limit))


class PublicFiles(StaticFiles):
    """점(.)으로 시작하는 경로(.git/config 등)는 내주지 않는다. 레포 폴더를 통째로 붙여도 안전하게."""

    def get_path(self, scope) -> str:
        path = super().get_path(scope)
        if any(part.startswith(".") and part != "." for part in path.replace("\\", "/").split("/")):
            raise HTTPException(status_code=404)
        return path


def mount_public(app: FastAPI) -> None:
    """PUBLIC_DIR 폴더가 있으면 /public 에 붙인다. 없으면 아무것도 안 함 (로컬 개발 때 에러 안 나게)."""
    directory = os.getenv("PUBLIC_DIR", "/public")
    if os.path.isdir(directory):
        app.mount("/public", PublicFiles(directory=directory, html=True), name="public")
