"""反向对照：不加范围过滤时测试必然变红（证明检查有效，而不是恒绿）。

安全类工单只报「全绿」不足以说明检查真的在起作用。这里对同一份数据
分别跑「有范围过滤」与「无范围过滤」两条查询，把差异断言下来：
无过滤时确实能看到越权数据（这正是要防的），有过滤时看不到。
"""
from __future__ import annotations

from sqlalchemy import select

from app.models.sales import Contract, FollowUp, Lead, Quotation
from app.scope.query import apply_sales_scope
from tests.conftest import ORG_B, REP_1, SITE_A1, make_user
from tests.dataset import build_dataset


def test_negative_control_unfiltered_query_leaks(session):
    """反向对照：去掉 apply_sales_scope 后，顾问能看到他人线索与跨 org 数据。"""
    build_dataset(session)
    user = make_user("sales_rep", user_id=REP_1, site_id=SITE_A1, team_member_ids=(REP_1,))

    unscoped = list(session.execute(select(Lead)).scalars().all())
    scoped = list(session.execute(apply_sales_scope(select(Lead), user, "lead")).scalars().all())

    assert len(unscoped) > len(scoped), "无过滤查询必须能看到更多数据，否则对照无意义"
    unscoped_orgs = {row.org_id for row in unscoped}
    scoped_orgs = {row.org_id for row in scoped}
    assert ORG_B in unscoped_orgs, "无过滤时跨 org 数据确实会被看到"
    assert ORG_B not in scoped_orgs, "加了范围过滤后跨 org 数据必须消失"


def test_negative_control_unfiltered_children_leak(session):
    """反向对照：去掉范围过滤后，跟进 / 报价 / 合同同样会泄漏。"""
    build_dataset(session)
    user = make_user("sales_rep", user_id=REP_1, site_id=SITE_A1, team_member_ids=(REP_1,))
    for model, entity in ((FollowUp, "follow_up"), (Quotation, "quotation"), (Contract, "contract")):
        unscoped = list(session.execute(select(model)).scalars().all())
        scoped = list(session.execute(apply_sales_scope(select(model), user, entity)).scalars().all())
        assert len(unscoped) > len(scoped), entity


def test_negative_control_masking_is_what_hides_phone(session):
    """反向对照：不走 mask_phone 时公海手机号是完整明文。"""
    from app.scope.masking import mask_phone

    build_dataset(session)
    raw = "000-0000-9876"
    assert raw.count("*") == 0
    masked = mask_phone(raw)
    assert masked != raw
    assert masked.endswith("9876")
    assert raw not in masked
