"""按角色构造数据范围策略。

角色与规则（来自需求原文，团队关系取自身份模块的部门与汇报线）：
  sales_rep        本人名下线索 + pool_status=public 公海线索
  sales_supervisor 本团队成员名下数据 + 公海
  site_manager     本会所 site_id 下全部数据
  member_manager   只读：已交接给本人的签约企业相关线索与合同
  sys_admin        全量（仍受 org 隔离约束）
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass

from app.iam.schemas import (
    MEMBER_MANAGER,
    SALES_REP,
    SALES_SUPERVISOR,
    SITE_MANAGER,
    SYS_ADMIN,
    AuthUser,
)


@dataclass(frozen=True)
class ScopePolicy:
    """一个用户在某一种实体上的可见范围。"""

    role: str
    org_id: uuid.UUID
    site_id: uuid.UUID | None
    owner_ids: tuple[uuid.UUID, ...]
    include_public_pool: bool
    include_all_in_org: bool
    include_all_in_site: bool
    include_handover_only: bool
    require_signed_contract: bool
    mask_public_phone: bool


def build_policy(user: AuthUser) -> ScopePolicy:
    """由身份信息构造范围策略。"""
    role = user.role
    owners = tuple(user.team_member_ids) if role == SALES_SUPERVISOR else (user.user_id,)
    return ScopePolicy(
        role=role,
        org_id=user.org_id,
        site_id=user.site_id,
        owner_ids=owners,
        include_public_pool=role in (SALES_REP, SALES_SUPERVISOR),
        include_all_in_org=role == SYS_ADMIN,
        include_all_in_site=role == SITE_MANAGER,
        include_handover_only=role == MEMBER_MANAGER,
        require_signed_contract=role == MEMBER_MANAGER,
        mask_public_phone=role in (SALES_REP, SALES_SUPERVISOR),
    )
