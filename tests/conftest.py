"""pytest 共享夹具：内存库 + 虚构测试数据。"""
from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.iam.schemas import AuthUser
from app.models import Base

ORG_A = uuid.UUID("11111111-1111-4111-8111-111111111111")
ORG_B = uuid.UUID("22222222-2222-4222-8222-222222222222")
SITE_A1 = uuid.UUID("aaaaaaaa-0000-4000-8000-000000000001")
SITE_A2 = uuid.UUID("aaaaaaaa-0000-4000-8000-000000000002")
SITE_B1 = uuid.UUID("aaaaaaaa-0000-4000-8000-000000000003")

REP_1 = uuid.UUID("10000000-0000-4000-8000-000000000001")
REP_2 = uuid.UUID("10000000-0000-4000-8000-000000000002")
REP_3 = uuid.UUID("10000000-0000-4000-8000-000000000003")
SUP_1 = uuid.UUID("10000000-0000-4000-8000-000000000004")
SUP_2 = uuid.UUID("10000000-0000-4000-8000-000000000005")
SITE_MGR_1 = uuid.UUID("10000000-0000-4000-8000-000000000006")
SITE_MGR_2 = uuid.UUID("10000000-0000-4000-8000-000000000007")
MEMBER_MGR = uuid.UUID("10000000-0000-4000-8000-000000000008")
SYS_ADMIN = uuid.UUID("10000000-0000-4000-8000-000000000009")
REP_B = uuid.UUID("20000000-0000-4000-8000-000000000001")

NOW = datetime(2026, 1, 5, 9, 0, tzinfo=UTC)


def _pg_url() -> str:
    """测试库连接串（PostgreSQL 模式）；只在环境变量给出时启用。"""
    return os.environ.get("SALES_SCOPE_TEST_DATABASE_URL", "")


@pytest.fixture()
def engine():
    """每个用例一个独立数据库。

    未设置 SALES_SCOPE_TEST_DATABASE_URL 时用内存 SQLite；
    设置了就用 PostgreSQL（每次用例建表再删表，保证用例之间互不影响）。
    """
    pg_url = _pg_url()
    if not pg_url:
        eng = create_engine(
            "sqlite+pysqlite:///:memory:",
            future=True,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(eng)
        yield eng
        eng.dispose()
        return

    schema = os.environ.get("SALES_SCOPE_TEST_PG_SCHEMA", "clawhunt_2328_test")
    eng = create_engine(
        pg_url,
        future=True,
        connect_args={"options": "-csearch_path=" + schema},
    )
    with eng.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.exec_driver_sql('CREATE SCHEMA IF NOT EXISTS "' + schema + '"')
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture()
def session(engine):
    with Session(engine) as s:
        yield s


def _lead(s: Session, **kw):
    """插入一条虚构线索。"""
    from app.models.sales import POOL_PRIVATE, Lead

    data = dict(
        org_id=ORG_A,
        site_id=SITE_A1,
        company_name="虚构企业",
        industry="虚构行业",
        source="虚构来源",
        pool_status=POOL_PRIVATE,
        pool_entered_at=None,
        owner_id=None,
        contact_name="虚构联系人",
        contact_phone="000-0000-0000",
        handed_over_to=None,
        handed_over_at=None,
        created_at=NOW,
        updated_at=NOW,
        deleted_at=None,
    )
    data.update(kw)
    row = Lead(**data)
    s.add(row)
    s.flush()
    return row


def make_user(role: str, **kw) -> AuthUser:
    """构造一个身份模块给出的 AuthUser（团队成员默认含本人）。"""
    user_id = kw.pop("user_id", REP_1)
    team = kw.pop("team_member_ids", (user_id,))
    defaults = dict(
        org_id=ORG_A,
        site_id=SITE_A1,
        department_id="虚构部门一",
        reports_to=None,
        display_name="虚构用户",
    )
    defaults.update(kw)
    return AuthUser(user_id=user_id, role=role, team_member_ids=tuple(team), **defaults)
