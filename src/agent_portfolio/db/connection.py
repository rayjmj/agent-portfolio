"""Postgres 连接与最小查询封装。"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import psycopg
from psycopg.rows import dict_row

from agent_portfolio.config import settings


@contextmanager
def get_connection() -> Iterator[psycopg.Connection]:
    dsn = settings.database_dsn
    if not dsn:
        raise RuntimeError("缺少 DATABASE_URL：请在 .env 中配置 Postgres 连接串")
    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        yield conn


def query(sql: str, params: tuple[Any, ...] | dict[str, Any] = ()) -> list[dict[str, Any]]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def execute(sql: str, params: tuple[Any, ...] | dict[str, Any] = ()) -> int:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.rowcount
