"""数据库引擎与会话工厂。URL 只来自环境变量，代码内不写死任何连接串。"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.config import Settings


def build_engine(
    database_url: str,
    pg_schema: str | None = None,
    poolclass: Any = None,
    echo: bool = False,
) -> Engine:
    """按 URL 构造引擎；PostgreSQL 时把 search_path 指向指定 schema。"""
    kwargs: dict[str, Any] = {"future": True, "echo": echo}
    if poolclass is not None:
        kwargs["poolclass"] = poolclass
    if database_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if ":memory:" in database_url:
            kwargs["poolclass"] = StaticPool
    elif database_url.startswith("postgresql") and pg_schema:
        kwargs["connect_args"] = {"options": "-csearch_path=" + pg_schema}
    return create_engine(database_url, **kwargs)


def ensure_pg_schema(engine: Engine, schema: str) -> None:
    """PostgreSQL 专用：确保 schema 存在（写入只落测试库内的独立 schema）。"""
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.exec_driver_sql('CREATE SCHEMA IF NOT EXISTS "' + schema + '"')


_engine: Engine | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        settings = Settings.from_env()
        _engine = build_engine(settings.database_url, pg_schema=settings.pg_schema)
    return _engine


def get_session() -> Iterator[Session]:
    """FastAPI 依赖：每个请求一个数据库会话。"""
    engine = get_engine()
    with Session(engine) as session:
        yield session
