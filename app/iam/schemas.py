"""身份相关的数据结构与角色常量。"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field

SALES_REP = "sales_rep"
SALES_SUPERVISOR = "sales_supervisor"
SITE_MANAGER = "site_manager"
MEMBER_MANAGER = "member_manager"
SYS_ADMIN = "sys_admin"

ROLE_ALL = (
    SALES_REP,
    SALES_SUPERVISOR,
    SITE_MANAGER,
    MEMBER_MANAGER,
    SYS_ADMIN,
)


class IdentityError(RuntimeError):
    """身份解析失败（令牌无效 / 身份模块不可用）。"""


@dataclass(frozen=True)
class AuthUser:
    """当前登录用户在招商范围内的身份信息。

    team_member_ids 由身份模块给出（部门 + 汇报线展开），包含用户本人。
    """

    user_id: uuid.UUID
    org_id: uuid.UUID
    site_id: uuid.UUID | None
    role: str
    department_id: str | None
    reports_to: uuid.UUID | None
    display_name: str
    team_member_ids: tuple[uuid.UUID, ...] = field(default_factory=tuple)

    def is_team_lead(self) -> bool:
        return self.role == SALES_SUPERVISOR
