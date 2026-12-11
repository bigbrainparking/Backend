from fastapi import APIRouter

from database import check_connection

router = APIRouter(tags=["상태 확인"])


@router.get("/health/db", summary="PostgreSQL 연결 확인", responses={503: {"description": "DB 연결 실패"}})
def db_health() -> dict[str, str]:
    check_connection()
    return {"status": "ok"}
