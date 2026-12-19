from datetime import date, datetime

from database import fetch_all, fetch_one
from schemas.festival_ops import Detection, Shortage, ShortageDay, ShortageLot, Zone


def festival_exists(festival_id: int) -> bool:
    """함수들이 없는 축제와 '반경 안 주차장 0곳'을 똑같이 0행으로 돌려줘서, 404 구분용으로 따로 확인한다."""
    return fetch_one("SELECT 1 AS ok FROM festival WHERE festival_id = %s", (festival_id,)) is not None


def list_zones(festival_id: int, at: datetime | None, radius: int) -> list[Zone]:
    rows = fetch_all(
        "SELECT * FROM api_festival_zones(%s, COALESCE(%s::timestamptz, now()), %s)",
        (festival_id, at, radius),
    )
    return [Zone.model_validate(r) for r in rows]


# day 를 생략하면 기준 시각(at, 없으면 지금)의 한국 날짜
_DETECTIONS_SQL = """
SELECT * FROM api_festival_detections(
    %s,
    COALESCE(%s::date, (COALESCE(%s::timestamptz, now()) AT TIME ZONE 'Asia/Seoul')::date),
    %s::timestamptz,
    %s)
"""


def list_detections(festival_id: int, day: date | None, at: datetime | None, radius: int) -> list[Detection]:
    rows = fetch_all(_DETECTIONS_SQL, (festival_id, day, at, at, radius))
    return [Detection.model_validate(r) for r in rows]


def get_shortage(festival_id: int, radius: int) -> Shortage:
    days = fetch_all("SELECT * FROM festival_shortage(%s, %s)", (festival_id, radius))
    lots = fetch_all("SELECT * FROM api_festival_shortage_lots(%s, %s)", (festival_id, radius))
    return Shortage(
        total_by_day=[ShortageDay.model_validate(r) for r in days],
        lots=[ShortageLot.model_validate(r) for r in lots],
    )
