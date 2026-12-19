from datetime import datetime

from database import fetch_all, fetch_one
from schemas.violations import MemoResult, StatusResult, ViolationDetail, ViolationListItem, ViolationLog


def list_violations(festival_id: int | None, start: datetime | None, end: datetime | None,
                    status: str | None, radius: int, limit: int, offset: int) -> list[ViolationListItem]:
    rows = fetch_all(
        "SELECT * FROM api_violation_list(%s, %s, %s, %s, %s, %s, %s)",
        (festival_id, start, end, status, radius, limit, offset),
    )
    return [ViolationListItem.model_validate(r) for r in rows]


def get_violation(violation_id: int) -> ViolationDetail | None:
    # api_violation_detail 에 없는 AI 신뢰도·탐지 장비는 violation 테이블(09_frontend.sql)에서 붙인다
    row = fetch_one(
        "SELECT d.*, v.confidence, v.device_id FROM api_violation_detail(%s) d "
        "JOIN violation v ON v.violation_id = d.violation_id",
        (violation_id,),
    )
    return ViolationDetail.model_validate(row) if row else None


def set_status(violation_id: int, status: str, user_id: int, memo: str | None) -> StatusResult | None:
    """처리자(user_id)는 로그인 토큰에서 꺼낸 값. 0행이면 None (없는 위반)."""
    row = fetch_one(
        "SELECT * FROM api_violation_set_status(%s, %s, %s, %s)",
        (violation_id, status, user_id, memo),
    )
    return StatusResult.model_validate(row) if row else None


def violation_exists(violation_id: int) -> bool:
    return fetch_one("SELECT 1 AS ok FROM violation WHERE violation_id = %s", (violation_id,)) is not None


def list_logs(violation_id: int) -> list[ViolationLog]:
    rows = fetch_all("SELECT * FROM api_violation_log(%s)", (violation_id,))
    return [ViolationLog.model_validate(r) for r in rows]


def add_memo(violation_id: int, user_id: int, memo: str) -> MemoResult | None:
    row = fetch_one("SELECT * FROM api_violation_add_memo(%s, %s, %s)", (violation_id, user_id, memo))
    return MemoResult.model_validate(row) if row else None
