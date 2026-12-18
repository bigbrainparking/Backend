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


def fetch_one(query: str, params: Sequence[Any] = ()) -> dict[str, Any] | None:
    """첫 번째 행 하나만 돌려준다. 결과가 없으면 None."""
    with psycopg.connect(**database_settings()) as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, params)
            return cursor.fetchone()


def check_connection() -> None:
    with psycopg.connect(**database_settings()) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
