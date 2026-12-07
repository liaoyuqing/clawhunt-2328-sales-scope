"""Alembic 环境：连接串只从环境变量读取。

变量：SALES_SCOPE_DATABASE_URL（必填）、SALES_SCOPE_PG_SCHEMA（可选）。
"""
from __future__ import annotations

import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context
from app.models import Base  # noqa: F401  （导入以注册全部表元数据）

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _database_url() -> str:
    url = os.environ.get("SALES_SCOPE_DATABASE_URL", "")
    if not url:
        raise RuntimeError("缺少环境变量 SALES_SCOPE_DATABASE_URL")
    return url


def run_migrations_offline() -> None:
    """离线模式：只输出 SQL。"""
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """在线模式：按需创建 schema，再跑迁移。"""
    url = _database_url()
    section = config.get_section(config.config_ini_section) or {}
    section["sqlalchemy.url"] = url
    schema = os.environ.get("SALES_SCOPE_PG_SCHEMA", "")
    connect_args = {}
    if url.startswith("postgresql") and schema:
        connect_args["options"] = "-csearch_path=" + schema
    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        connect_args=connect_args,
    )

    if url.startswith("postgresql") and schema:
        with connectable.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            conn.exec_driver_sql('CREATE SCHEMA IF NOT EXISTS "' + schema + '"')

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
