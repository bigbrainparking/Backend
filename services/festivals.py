from datetime import date

from database import fetch_all
from schemas.festivals import Festival

# api_festival_list 에는 약칭이 없어서 festival 테이블의 short_name(09_frontend.sql)을 붙인다.
# WITH ORDINALITY 로 DB 함수가 정한 순서(진행중 → 예정 → 종료)를 그대로 유지한다.
FESTIVAL_LIST_SQL = """
SELECT l.*, f.short_name
FROM {func} WITH ORDINALITY AS l
JOIN festival f USING (festival_id)
ORDER BY l.ordinality
"""


def festival_list_query(today: date | None) -> tuple[str, tuple]:
    if today is None:
        return FESTIVAL_LIST_SQL.format(func="api_festival_list()"), ()
    return FESTIVAL_LIST_SQL.format(func="api_festival_list(%s)"), (today,)


def list_festivals(today: date | None) -> list[Festival]:
    query, params = festival_list_query(today)
    return [Festival.model_validate(row) for row in fetch_all(query, params)]
