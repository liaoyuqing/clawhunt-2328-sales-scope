"""构造覆盖全部角色规则的虚构数据集。

线索：
  own               顾问1本人名下（甲会所一）
  other             顾问2名下（甲会所一）
  team2             顾问3名下（甲会所二，隶属另一位主管）
  public            公海线索（曾归顾问2，已入公海）
  site2             甲会所二 的顾问1名下线索（会所负责人可见，顾问1 在会所一不可见）
  otherorg          乙租户数据（跨 org，任何角色都不可见）
  handover          已交接给会员经理，且已签约
  handover_unsigned 已交接给会员经理，未签约
  softdel           已软删除
"""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy.orm import Session

from app.models.sales import (
    CONTRACT_DRAFT,
    CONTRACT_SIGNED,
    POOL_PUBLIC,
    Contract,
    FollowUp,
    Quotation,
    Visit,
)
from tests.conftest import (
    MEMBER_MGR,
    NOW,
    ORG_A,
    ORG_B,
    REP_1,
    REP_2,
    REP_3,
    REP_B,
    SITE_A1,
    SITE_A2,
    SITE_B1,
    _lead,
)


def build_dataset(session: Session) -> dict:
    """写入虚构数据集并返回各记录引用。"""
    own = _lead(session, company_name="虚构企业甲一", owner_id=REP_1, contact_phone="000-0000-1111")
    other = _lead(session, company_name="虚构企业甲二", owner_id=REP_2, contact_phone="000-0000-2222")
    team2 = _lead(session, company_name="虚构企业甲三", owner_id=REP_3, contact_phone="000-0000-3333")
    public = _lead(
        session,
        company_name="虚构企业公海",
        industry="虚构行业公海",
        source="虚构来源公海",
        pool_status=POOL_PUBLIC,
        pool_entered_at=NOW + timedelta(days=3),
        owner_id=REP_2,
        contact_phone="000-0000-9876",
    )
    site2 = _lead(
        session, company_name="虚构企业会所二", site_id=SITE_A2, owner_id=REP_1, contact_phone="000-0000-4444"
    )
    otherorg = _lead(
        session,
        company_name="虚构企业乙租户",
        org_id=ORG_B,
        site_id=SITE_B1,
        owner_id=REP_B,
        contact_phone="000-0000-5555",
    )
    handover = _lead(
        session,
        company_name="虚构企业已交接",
        owner_id=REP_1,
        handed_over_to=MEMBER_MGR,
        handed_over_at=NOW + timedelta(days=1),
        contact_phone="000-0000-6666",
    )
    handover_unsigned = _lead(
        session,
        company_name="虚构企业已交接未签约",
        owner_id=REP_1,
        handed_over_to=MEMBER_MGR,
        handed_over_at=NOW + timedelta(days=1),
        contact_phone="000-0000-7777",
    )
    softdel = _lead(
        session, company_name="虚构企业已删除", owner_id=REP_1, deleted_at=NOW
    )

    fu_own = FollowUp(
        lead_id=own.id,
        org_id=ORG_A,
        site_id=SITE_A1,
        content="虚构跟进甲一",
        contact_phone="000-0000-1111",
        occurred_at=NOW,
        created_at=NOW,
        updated_at=NOW,
    )
    fu_other = FollowUp(
        lead_id=other.id,
        org_id=ORG_A,
        site_id=SITE_A1,
        content="虚构跟进甲二",
        contact_phone="000-0000-2222",
        occurred_at=NOW,
        created_at=NOW,
        updated_at=NOW,
    )
    fu_public = FollowUp(
        lead_id=public.id,
        org_id=ORG_A,
        site_id=SITE_A1,
        content="虚构跟进公海",
        contact_phone="000-0000-9876",
        occurred_at=NOW,
        created_at=NOW,
        updated_at=NOW,
    )
    fu_otherorg = FollowUp(
        lead_id=otherorg.id,
        org_id=ORG_B,
        site_id=SITE_B1,
        content="虚构跟进乙租户",
        contact_phone="000-0000-5555",
        occurred_at=NOW,
        created_at=NOW,
        updated_at=NOW,
    )

    vs_own = Visit(
        lead_id=own.id,
        org_id=ORG_A,
        site_id=SITE_A1,
        visited_at=NOW,
        visitor_count=2,
        note="虚构参观甲一",
        created_at=NOW,
        updated_at=NOW,
    )
    vs_other = Visit(
        lead_id=other.id,
        org_id=ORG_A,
        site_id=SITE_A1,
        visited_at=NOW,
        visitor_count=3,
        note="虚构参观甲二",
        created_at=NOW,
        updated_at=NOW,
    )

    q_own = Quotation(
        lead_id=own.id,
        org_id=ORG_A,
        site_id=SITE_A1,
        amount_cents=12345600,
        status="draft",
        issued_at=NOW,
        note="虚构报价甲一",
        created_at=NOW,
        updated_at=NOW,
    )
    q_other = Quotation(
        lead_id=other.id,
        org_id=ORG_A,
        site_id=SITE_A1,
        amount_cents=2222000,
        status="draft",
        issued_at=NOW,
        note="虚构报价甲二",
        created_at=NOW,
        updated_at=NOW,
    )

    c_own = Contract(
        lead_id=own.id,
        org_id=ORG_A,
        site_id=SITE_A1,
        amount_cents=33445500,
        status=CONTRACT_DRAFT,
        created_at=NOW,
        updated_at=NOW,
    )
    c_other = Contract(
        lead_id=other.id,
        org_id=ORG_A,
        site_id=SITE_A1,
        amount_cents=44556600,
        status=CONTRACT_DRAFT,
        created_at=NOW,
        updated_at=NOW,
    )
    c_signed = Contract(
        lead_id=handover.id,
        org_id=ORG_A,
        site_id=SITE_A1,
        amount_cents=55667700,
        status=CONTRACT_SIGNED,
        signed_at=NOW,
        created_at=NOW,
        updated_at=NOW,
    )
    c_unsigned = Contract(
        lead_id=handover_unsigned.id,
        org_id=ORG_A,
        site_id=SITE_A1,
        amount_cents=66778800,
        status=CONTRACT_DRAFT,
        created_at=NOW,
        updated_at=NOW,
    )

    session.add_all(
        [
            fu_own,
            fu_other,
            fu_public,
            fu_otherorg,
            vs_own,
            vs_other,
            q_own,
            q_other,
            c_own,
            c_other,
            c_signed,
            c_unsigned,
        ]
    )
    session.flush()
    return {
        "own": own,
        "other": other,
        "team2": team2,
        "public": public,
        "site2": site2,
        "otherorg": otherorg,
        "handover": handover,
        "handover_unsigned": handover_unsigned,
        "softdel": softdel,
        "fu_own": fu_own,
        "fu_other": fu_other,
        "fu_public": fu_public,
        "fu_otherorg": fu_otherorg,
        "vs_own": vs_own,
        "vs_other": vs_other,
        "q_own": q_own,
        "q_other": q_other,
        "c_own": c_own,
        "c_other": c_other,
        "c_signed": c_signed,
        "c_unsigned": c_unsigned,
    }
