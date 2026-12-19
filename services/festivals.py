from datetime import date

from database import fetch_all
from schemas.festivals import Festival


def festival_list_query(today: date | None) -> tuple[str, tuple]:
    """api_festival_list 가 short_name 까지 돌려준다 (DB 09_frontend.sql, 12/19)."""
    if today is None:
        return "SELECT * FROM api_festival_list()", ()
    return "SELECT * FROM api_festival_list(%s)", (today,)


def list_festivals(today: date | None) -> list[Festival]:
    query, params = festival_list_query(today)
    return [Festival.model_validate(row) for row in fetch_all(query, params)]
