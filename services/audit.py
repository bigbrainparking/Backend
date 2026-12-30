"""활동 기록 (DB 15_audit.sql, 설명은 DB 레포 docs/AUDIT.md).

차량번호·증거 파일·계정 목록을 본 사람을 audit_log 에 남긴다.
계정을 바꾼 사람은 services/admin.py 가 fetch_one(actor=...) 로 넘긴다.
"""

import logging
from datetime import datetime

import psycopg

from database import fetch_all, fetch_one
from schemas.admin import Activity

logger = logging.getLogger("uvicorn.error")

# 목록은 10초마다, 영상은 나눠 받기(Range)로 여러 번 불리므로 같은 사람·같은 대상은 10분에 한 번만 남긴다
SKIP_MINUTES = 10


def record_view(user_id: int, action: str, ip: str | None,
                target_type: str | None = None, target_id: str | None = None) -> None:
    """조회 기록 한 줄. 기록에 실패해도 화면은 그대로 나가고, 원인은 서버 로그에만 남는다.

    action 은 DB 가 정한 이름만 된다: 위반 목록 조회 / 위반 상세 조회 / 증거 파일 열람 / 계정 목록 조회 / 보고서 내려받기
    """
    try:
        fetch_one("SELECT api_audit_write(%s, %s, %s, %s, %s, %s) AS ok",
                  (user_id, action, target_type, target_id, ip, SKIP_MINUTES))
    except psycopg.Error as exc:
        logger.error("활동 기록 실패 user_id=%s %s %s: %s: %s", user_id, action, target_id, type(exc).__name__, exc)


def list_activities(user_id: int | None, start: datetime | None, end: datetime | None, limit: int) -> list[Activity]:
    """생략한 기간은 넘기지 않아야 DB 기본값(최근 30일)이 쓰인다."""
    given = {"p_user_id": user_id, "p_from": start, "p_to": end, "p_limit": limit}
    given = {k: v for k, v in given.items() if v is not None}
    args = ", ".join(f"{k} => %s" for k in given)
    return [Activity.model_validate(r)
            for r in fetch_all(f"SELECT * FROM api_activity_list({args})", tuple(given.values()))]
