"""权限矩阵测试：5 个角色 × 4 类对象（线索 / 跟进 / 报价 / 合同）每格一个用例。

矩阵语义（来自需求原文）：
  sales_rep        只看本人名下 + 公海；公海只给企业名/行业/来源/进入公海时间，手机号仅后 4 位
  sales_supervisor 本团队成员名下 + 公海
  site_manager     本会所 site_id 下全部
  member_manager   只读：已交接给本人的**签约企业**相关线索与合同
  sys_admin        全量（仍受 org 隔离）

每个用例都显式断言「该看到的看得到 / 不该看到的看不到」，而不是只断言数量。
"""
from __future__ import annotations

import pytest
from sqlalchemy import select

from app.models.sales import Contract, FollowUp, Lead, Quotation
from app.scope.query import apply_sales_scope
from tests.conftest import (
    MEMBER_MGR,
    REP_1,
    REP_2,
    SITE_A1,
    SITE_MGR_1,
    SUP_1,
    SYS_ADMIN,
    make_user,
)
from tests.dataset import build_dataset

ROLE_REP = "sales_rep"
ROLE_SUP = "sales_supervisor"
ROLE_SITE = "site_manager"
ROLE_MEMBER = "member_manager"
ROLE_ADMIN = "sys_admin"


@pytest.fixture()
def data(session):
    return build_dataset(session)


def _ids(session, user, entity):
    stmt = apply_sales_scope(select(entity), user, entity)
    return {row.id for row in session.execute(stmt).scalars().all()}


def _rep():
    """顾问甲一：只看本人 + 公海。"""
    return make_user(ROLE_REP, user_id=REP_1, site_id=SITE_A1, team_member_ids=(REP_1,))


def _sup():
    """主管甲一：团队 = 顾问甲一 + 顾问甲二（同部门同汇报线）。"""
    return make_user(
        ROLE_SUP,
        user_id=SUP_1,
        site_id=SITE_A1,
        team_member_ids=(SUP_1, REP_1, REP_2),
    )


def _site_mgr():
    """会所负责人甲一：甲会所一。"""
    return make_user(ROLE_SITE, user_id=SITE_MGR_1, site_id=SITE_A1, team_member_ids=(SITE_MGR_1,))


def _member_mgr():
    """会员经理甲一。"""
    return make_user(ROLE_MEMBER, user_id=MEMBER_MGR, site_id=SITE_A1, team_member_ids=(MEMBER_MGR,))


def _admin():
    """系统管理员甲一。"""
    return make_user(ROLE_ADMIN, user_id=SYS_ADMIN, site_id=SITE_A1, team_member_ids=(SYS_ADMIN,))


# ───────────────────────── 顾问 sales_rep ─────────────────────────


def test_matrix_rep_lead(session, data):
    """[矩阵 1/20] sales_rep × 线索：本人 + 公海可见；他人名下与跨 org 不可见。"""
    user = _rep()
    visible = _ids(session, user, Lead)
    assert data["own"].id in visible
    assert data["public"].id in visible
    assert data["other"].id not in visible
    assert data["team2"].id not in visible
    assert data["otherorg"].id not in visible
    assert data["softdel"].id not in visible


def test_matrix_rep_follow_up(session, data):
    """[矩阵 2/20] sales_rep × 跟进：本人线索与公海线索下的跟进可见，他人名下不可见。"""
    user = _rep()
    visible = _ids(session, user, FollowUp)
    assert data["fu_own"].id in visible
    assert data["fu_public"].id in visible
    assert data["fu_other"].id not in visible
    assert data["fu_otherorg"].id not in visible


def test_matrix_rep_quotation(session, data):
    """[矩阵 3/20] sales_rep × 报价：本人名下可见，他人名下不可见。"""
    user = _rep()
    visible = _ids(session, user, Quotation)
    assert data["q_own"].id in visible
    assert data["q_other"].id not in visible


def test_matrix_rep_contract(session, data):
    """[矩阵 4/20] sales_rep × 合同：本人名下可见，他人名下不可见。"""
    user = _rep()
    visible = _ids(session, user, Contract)
    assert data["c_own"].id in visible
    assert data["c_other"].id not in visible
    # c_signed 挂在顾问本人名下的已交接线索上，按「归属本人」规则仍然可见
    assert data["c_signed"].id in visible


# ───────────────────────── 主管 sales_supervisor ─────────────────────────


def test_matrix_sup_lead(session, data):
    """[矩阵 5/20] sales_supervisor × 线索：本团队成员名下 + 公海可见，另一团队不可见。"""
    user = _sup()
    visible = _ids(session, user, Lead)
    assert data["own"].id in visible
    assert data["other"].id in visible
    assert data["public"].id in visible
    assert data["team2"].id not in visible
    assert data["otherorg"].id not in visible


def test_matrix_sup_follow_up(session, data):
    """[矩阵 6/20] sales_supervisor × 跟进：团队成员名下与公海线索的跟进可见。"""
    user = _sup()
    visible = _ids(session, user, FollowUp)
    assert data["fu_own"].id in visible
    assert data["fu_other"].id in visible
    assert data["fu_public"].id in visible
    assert data["fu_otherorg"].id not in visible


def test_matrix_sup_quotation(session, data):
    """[矩阵 7/20] sales_supervisor × 报价：团队成员名下报价可见。"""
    user = _sup()
    visible = _ids(session, user, Quotation)
    assert data["q_own"].id in visible
    assert data["q_other"].id in visible


def test_matrix_sup_contract(session, data):
    """[矩阵 8/20] sales_supervisor × 合同：团队成员名下合同可见。"""
    user = _sup()
    visible = _ids(session, user, Contract)
    assert data["c_own"].id in visible
    assert data["c_other"].id in visible


# ───────────────────────── 会所负责人 site_manager ─────────────────────────


def test_matrix_site_lead(session, data):
    """[矩阵 9/20] site_manager × 线索：本会所全部可见，另一会所与跨 org 不可见。"""
    user = _site_mgr()
    visible = _ids(session, user, Lead)
    assert data["own"].id in visible
    assert data["other"].id in visible
    assert data["public"].id in visible
    assert data["site2"].id not in visible
    assert data["otherorg"].id not in visible


def test_matrix_site_follow_up(session, data):
    """[矩阵 10/20] site_manager × 跟进：本会所全部跟进可见。"""
    user = _site_mgr()
    visible = _ids(session, user, FollowUp)
    assert data["fu_own"].id in visible
    assert data["fu_other"].id in visible
    assert data["fu_public"].id in visible
    assert data["fu_otherorg"].id not in visible


def test_matrix_site_quotation(session, data):
    """[矩阵 11/20] site_manager × 报价：本会所全部报价可见。"""
    user = _site_mgr()
    visible = _ids(session, user, Quotation)
    assert data["q_own"].id in visible
    assert data["q_other"].id in visible


def test_matrix_site_contract(session, data):
    """[矩阵 12/20] site_manager × 合同：本会所全部合同可见。"""
    user = _site_mgr()
    visible = _ids(session, user, Contract)
    assert data["c_own"].id in visible
    assert data["c_other"].id in visible


# ───────────────────────── 会员经理 member_manager ─────────────────────────


def test_matrix_member_lead(session, data):
    """[矩阵 13/20] member_manager × 线索：只读已交接给本人**且已签约**的线索。"""
    user = _member_mgr()
    visible = _ids(session, user, Lead)
    assert data["handover"].id in visible
    assert data["handover_unsigned"].id not in visible
    assert data["own"].id not in visible
    assert data["public"].id not in visible
    assert data["otherorg"].id not in visible


def test_matrix_member_follow_up(session, data):
    """[矩阵 14/20] member_manager × 跟进：跟进不属于「签约企业相关」，一律不可见。"""
    user = _member_mgr()
    visible = _ids(session, user, FollowUp)
    assert visible == set()


def test_matrix_member_quotation(session, data):
    """[矩阵 15/20] member_manager × 报价：报价不属于「签约企业相关」，一律不可见。"""
    user = _member_mgr()
    visible = _ids(session, user, Quotation)
    assert visible == set()


def test_matrix_member_contract(session, data):
    """[矩阵 16/20] member_manager × 合同：只读已交接给本人且状态为已签约的合同。"""
    user = _member_mgr()
    visible = _ids(session, user, Contract)
    assert data["c_signed"].id in visible
    assert data["c_unsigned"].id not in visible
    assert data["c_own"].id not in visible
    assert data["c_other"].id not in visible


# ───────────────────────── 系统管理员 sys_admin ─────────────────────────


def test_matrix_admin_lead(session, data):
    """[矩阵 17/20] sys_admin × 线索：本 org 全量可见，跨 org 仍不可见。"""
    user = _admin()
    visible = _ids(session, user, Lead)
    assert data["own"].id in visible
    assert data["other"].id in visible
    assert data["public"].id in visible
    assert data["site2"].id in visible
    assert data["handover"].id in visible
    assert data["otherorg"].id not in visible
    assert data["softdel"].id not in visible


def test_matrix_admin_follow_up(session, data):
    """[矩阵 18/20] sys_admin × 跟进：本 org 全量可见，跨 org 仍不可见。"""
    user = _admin()
    visible = _ids(session, user, FollowUp)
    assert data["fu_own"].id in visible
    assert data["fu_other"].id in visible
    assert data["fu_public"].id in visible
    assert data["fu_otherorg"].id not in visible


def test_matrix_admin_quotation(session, data):
    """[矩阵 19/20] sys_admin × 报价：本 org 全量可见。"""
    user = _admin()
    visible = _ids(session, user, Quotation)
    assert data["q_own"].id in visible
    assert data["q_other"].id in visible


def test_matrix_admin_contract(session, data):
    """[矩阵 20/20] sys_admin × 合同：本 org 全量可见。"""
    user = _admin()
    visible = _ids(session, user, Contract)
    assert data["c_own"].id in visible
    assert data["c_other"].id in visible
    assert data["c_signed"].id in visible
    assert data["c_unsigned"].id in visible
