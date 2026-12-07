"""AC2 / AC3 / AC4 专项用例 + 范围助手的行为用例。

AC2 顾问按 id 请求他人名下线索返回 404
AC3 公海线索对顾问返回的手机号只含后 4 位明文
AC4 跨 org 查询返回空结果
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select

from app.models.sales import POOL_PUBLIC, Contract, FollowUp, Lead, Quotation, Visit
from app.scope.masking import mask_phone
from app.scope.query import ScopeError, apply_sales_scope, apply_sales_scope_by_id
from tests.conftest import (
    ORG_A,
    ORG_B,
    REP_1,
    REP_2,
    SITE_A1,
    make_user,
)
from tests.dataset import build_dataset


@pytest.fixture()
def data(session):
    return build_dataset(session)


def _rep():
    return make_user("sales_rep", user_id=REP_1, site_id=SITE_A1, team_member_ids=(REP_1,))


# ───────────────────────── AC2：越权按 id 访问 → 404 ─────────────────────────


def test_ac2_rep_reads_other_owner_lead_returns_404(session, data):
    """AC2：顾问按 id 取他人名下线索 → 查询结果为空（接口层据此返回 404）。"""
    user = _rep()
    stmt = apply_sales_scope_by_id(select(Lead), user, "lead", data["other"].id)
    found = session.execute(stmt).scalar_one_or_none()
    assert found is None, "顾问不得看到他人名下的线索"

    stmt2 = apply_sales_scope_by_id(select(Lead), user, "lead", data["own"].id)
    assert session.execute(stmt2).scalar_one_or_none() is not None, "本人名下线索应当可见"


def test_ac2_rep_reads_other_owner_children_returns_404(session, data):
    """AC2 延伸：他人名下线索的跟进 / 参观 / 报价 / 合同按 id 访问同样为空。"""
    user = _rep()
    for entity, record in (
        (FollowUp, data["fu_other"]),
        (Quotation, data["q_other"]),
        (Contract, data["c_other"]),
    ):
        stmt = apply_sales_scope_by_id(select(entity), user, entity, record.id)
        assert session.execute(stmt).scalar_one_or_none() is None


def test_ac2_rep_reads_public_pool_lead_is_allowed(session, data):
    """AC2 边界：公海线索按 id 访问是允许的（顾问可见公海）。"""
    user = _rep()
    stmt = apply_sales_scope_by_id(select(Lead), user, "lead", data["public"].id)
    assert session.execute(stmt).scalar_one_or_none() is not None


def test_ac2_unknown_id_and_out_of_scope_id_are_indistinguishable(session, data):
    """AC2 边界：越权 id 与完全不存在的 id 在查询层都表现为「查不到」，不暴露存在性。"""
    user = _rep()
    out_of_scope = session.execute(
        apply_sales_scope_by_id(select(Lead), user, "lead", data["other"].id)
    ).scalar_one_or_none()
    nonexistent = session.execute(
        apply_sales_scope_by_id(select(Lead), user, "lead", uuid.uuid4())
    ).scalar_one_or_none()
    assert out_of_scope is None
    assert nonexistent is None
    assert (out_of_scope is None) == (nonexistent is None)


# ───────────────────────── AC3：公海手机号仅后 4 位明文 ─────────────────────────


def test_ac3_public_pool_phone_masked_for_rep(session, data):
    """AC3：公海线索手机号脱敏后只含后 4 位明文。"""
    phone = data["public"].contact_phone
    masked = mask_phone(phone)
    assert masked is not None
    assert masked.endswith(phone[-4:])
    assert masked.count("*") == len(phone) - 4
    assert phone[:-4] not in masked
    assert "*" * (len(phone) - 4) + phone[-4:] == masked


def test_ac3_mask_phone_boundary_values():
    """AC3 边界：None / 空串 / 超短号码 / 标准 11 位手机号。"""
    assert mask_phone(None) is None
    assert mask_phone("") is None
    assert mask_phone("   ") is None
    assert mask_phone("1234") == "1234"
    assert mask_phone("12345") == "*2345"
    assert mask_phone("13800001234") == "*******1234"


def test_ac3_public_lead_only_returns_whitelisted_fields(session, data):
    """AC3 边界：公海线索只返回企业名 / 行业 / 来源 / 进入公海时间（字段级收敛）。"""
    from app.scope.masking import public_lead_fields

    fields = public_lead_fields(data["public"])
    assert set(fields) == {
        "id",
        "company_name",
        "industry",
        "source",
        "pool_entered_at",
        "pool_status",
        "owner_id",
    }
    assert fields["company_name"] == "虚构企业公海"
    assert fields["industry"] == "虚构行业公海"
    assert fields["source"] == "虚构来源公海"
    assert fields["pool_entered_at"] is not None


def test_ac3_rep_own_lead_phone_not_masked(session, data):
    """AC3 边界：本人名下（非公海）线索手机号不脱敏。"""
    user = _rep()
    stmt = apply_sales_scope_by_id(select(Lead), user, "lead", data["own"].id)
    lead = session.execute(stmt).scalar_one()
    assert lead.contact_phone == data["own"].contact_phone


# ───────────────────────── AC4：跨 org 一律不可见 ─────────────────────────


@pytest.mark.parametrize("entity", ["lead", "follow_up", "visit", "quotation", "contract"])
def test_ac4_cross_org_returns_empty(session, data, entity):
    """AC4：任何角色查询另一个 org 的数据都返回空结果。"""
    model = {
        "lead": Lead,
        "follow_up": FollowUp,
        "visit": Visit,
        "quotation": Quotation,
        "contract": Contract,
    }[entity]
    # 甲 org 的系统管理员查询时，乙 org 的记录一律不可见
    user_a = make_user("sys_admin", user_id=REP_1, org_id=ORG_A, site_id=SITE_A1)
    stmt_a = apply_sales_scope(select(model), user_a, entity)
    rows_a = list(session.execute(stmt_a).scalars().all())
    assert all(row.org_id != ORG_B for row in rows_a), "甲 org 视角不得出现乙 org 的记录"

    # 乙 org 的系统管理员查询时，甲 org 的记录一律不可见（乙 org 只有 1 条线索 + 1 条跟进）
    user_b = make_user("sys_admin", user_id=REP_1, org_id=ORG_B, site_id=SITE_A1)
    stmt_b = apply_sales_scope(select(model), user_b, entity)
    rows_b = list(session.execute(stmt_b).scalars().all())
    assert all(row.org_id != ORG_A for row in rows_b), "乙 org 视角不得出现甲 org 的记录"
    if entity == "lead":
        assert len(rows_b) == 1, "乙 org 管理员只应看到乙 org 自己的 1 条线索"
    if entity == "follow_up":
        assert len(rows_b) == 1, "乙 org 管理员只应看到乙 org 自己的 1 条跟进"


def test_ac4_cross_org_lead_not_visible_to_rep(session, data):
    """AC4：乙 org 的线索对甲 org 的顾问不可见（列表与按 id 两条路径）。"""
    user = _rep()
    stmt = apply_sales_scope(select(Lead), user, "lead")
    rows = list(session.execute(stmt).scalars().all())
    assert data["otherorg"].id not in {row.id for row in rows}
    by_id = session.execute(
        apply_sales_scope_by_id(select(Lead), user, "lead", data["otherorg"].id)
    ).scalar_one_or_none()
    assert by_id is None


def test_ac4_cross_org_follow_up_not_visible(session, data):
    """AC4：乙 org 的跟进记录对甲 org 顾问不可见。"""
    user = _rep()
    stmt = apply_sales_scope(select(FollowUp), user, "follow_up")
    rows = list(session.execute(stmt).scalars().all())
    assert data["fu_otherorg"].id not in {row.id for row in rows}


# ───────────────────────── 范围助手的通用行为 ─────────────────────────


def test_scope_rejects_unknown_entity(session):
    """边界：实体类型不支持时抛 ScopeError，避免漏过滤。"""
    user = _rep()
    with pytest.raises(ScopeError):
        apply_sales_scope(select(Lead), user, "invoice")


def test_scope_filters_soft_deleted(session, data):
    """边界：软删除记录（deleted_at 非空）对所有角色都不可见。"""
    user = make_user("sys_admin", user_id=REP_1, site_id=SITE_A1)
    stmt = apply_sales_scope(select(Lead), user, "lead")
    rows = list(session.execute(stmt).scalars().all())
    assert data["softdel"].id not in {row.id for row in rows}


def test_scope_public_pool_visible_to_supervisor(session, data):
    """边界：主管同样能看到公海线索。"""
    user = make_user(
        "sales_supervisor",
        user_id=REP_1,
        site_id=SITE_A1,
        team_member_ids=(REP_1, REP_2),
    )
    stmt = apply_sales_scope(select(Lead), user, "lead")
    rows = list(session.execute(stmt).scalars().all())
    assert data["public"].id in {row.id for row in rows}
    assert data["public"].pool_status == POOL_PUBLIC
