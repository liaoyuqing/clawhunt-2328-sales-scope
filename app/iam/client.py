"""身份客户端工厂：桩实现 / HTTP 实现，二者接口一致。"""
from __future__ import annotations

from typing import Protocol

from app.config import Settings
from app.iam.schemas import AuthUser, IdentityError


class IdentityClient(Protocol):
    """身份模块接入协议。"""

    def resolve_user(self, token: str) -> AuthUser:
        """按令牌解析当前用户；失败抛 IdentityError。"""
        ...

    def team_members(self, user: AuthUser) -> tuple:
        """返回团队成员 id 集合（含本人）。"""
        ...


def build_identity_client(settings: Settings) -> IdentityClient:
    """按环境变量选择实现：SALES_SCOPE_IAM_PROVIDER=stub|http。"""
    provider = (settings.iam_provider or "stub").strip().lower()
    if provider == "http":
        from app.iam.http_client import HttpIdentityClient

        return HttpIdentityClient(
            base_url=settings.iam_base_url,
            token=settings.iam_token,
            timeout_seconds=settings.iam_timeout_seconds,
        )
    from app.iam.stub import StubIdentityClient

    return StubIdentityClient()


__all__ = ["IdentityClient", "build_identity_client", "AuthUser", "IdentityError"]
