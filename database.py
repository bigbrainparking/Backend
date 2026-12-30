from collections.abc import Sequence
from typing import Any

import psycopg
from psycopg.rows import dict_row

from config import database_settings


def fetch_all(query: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
    with psycopg.connect(**database_settings()) as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()


def fetch_one(query: str, params: Sequence[Any] = (),
              actor: tuple[int, str | None] | None = None) -> dict[str, Any] | None:
    """첫 번째 행 하나만 돌려준다. 결과가 없으면 None.

    actor=(user_id, ip) 를 주면 같은 트랜잭션에서 DB 에 누가 하는 일인지 알려준다 (계정 변경 기록 audit_log 용).
    """
    with psycopg.connect(**database_settings()) as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            if actor is not None:
                cursor.execute("SELECT set_config('app.user_id', %s, true), set_config('app.ip', %s, true)",
                               (str(actor[0]), actor[1] or ""))
            cursor.execute(query, params)
            return cursor.fetchone()


def check_connection() -> None:
    with psycopg.connect(**database_settings()) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
