"""统一身份模块（S2-IAM）接入层。

本单只依赖「身份与数据范围」两个能力：
  1) 由令牌解析出当前用户（id / org_id / site_id / role / 部门 / 汇报线）；
  2) 由主管解析出团队成员 id 集合（部门 + 汇报线）。
身份模块接口未就绪时使用桩（StubIdentityClient），对接点见 README「对接点」一节。
"""
from app.iam.client import IdentityClient, build_identity_client
from app.iam.schemas import (
    MEMBER_MANAGER,
    ROLE_ALL,
    SALES_REP,
    SALES_SUPERVISOR,
    SITE_MANAGER,
    SYS_ADMIN,
    AuthUser,
    IdentityError,
)

__all__ = [
    "IdentityClient",
    "build_identity_client",
    "AuthUser",
    "IdentityError",
    "ROLE_ALL",
    "SALES_REP",
    "SALES_SUPERVISOR",
    "SITE_MANAGER",
    "MEMBER_MANAGER",
    "SYS_ADMIN",
]
