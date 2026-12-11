from datetime import date

from database import fetch_all
from schemas.festivals import Festival


def list_festivals(today: date | None) -> list[Festival]:
    if today is None:
        rows = fetch_all("SELECT * FROM api_festival_list()")
    else:
        rows = fetch_all("SELECT * FROM api_festival_list(%s)", (today,))
    return [Festival.model_validate(row) for row in rows]
