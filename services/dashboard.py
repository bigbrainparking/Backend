from datetime import datetime
from typing import Any

from database import fetch_one
from schemas.dashboard import DataInfo, FestivalKpi

# at 을 생략하면 DB 의 now() 를 쓴다 (실서비스). 시연·개발 때는 더미 기간 안의 시각을 넘긴다.
_KPI_SQL = "SELECT * FROM api_festival_kpi(%s, COALESCE(%s::timestamptz, now()), %s)"
_MAP_SQL = "SELECT api_festival_map(%s, COALESCE(%s::timestamptz, now()), %s) AS geo"


def get_festival_kpi(festival_id: int, at: datetime | None, radius: int) -> FestivalKpi | None:
    """없는 축제면 None (라우터에서 404 처리)."""
    row = fetch_one(_KPI_SQL, (festival_id, at, radius))
    return FestivalKpi.model_validate(row) if row else None


def get_festival_map(festival_id: int, at: datetime | None, radius: int) -> dict[str, Any] | None:
    """GeoJSON 을 그대로 돌려준다. 없는 축제면 None (라우터에서 404 처리)."""
    row = fetch_one(_MAP_SQL, (festival_id, at, radius))
    geo = row["geo"] if row else None
    if not geo or geo.get("festival") is None:
        return None
    return geo


def get_data_info() -> DataInfo:
    return DataInfo.model_validate(fetch_one("SELECT * FROM api_data_info()"))
