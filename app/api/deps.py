"""FastAPI 依赖：get_sales_scope。

职责：
  1) 从请求头取身份令牌，交给身份模块（桩或 HTTP）解析出当前用户；
  2) 暴露 SalesScope 给路由层，路由层所有查询必须经过它取语句。

令牌通过 HTTP 头传递；头名固定为 Authorization 与 X-Identity-Token。
"""
from __future__ import annotations

from fastapi import Depends, Header, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import get_session
from app.iam.client import build_identity_client
from app.iam.schemas import AuthUser, IdentityError
from app.scope.query import apply_sales_scope, apply_sales_scope_by_id


class SalesScope:
    """FastAPI 依赖产物：把「当前用户 + 范围过滤」打包给路由。

    路由层不允许直接 select() 后查表，必须走 scope.stmt() / scope.one()。
    """

    def __init__(self, user: AuthUser, session: Session) -> None:
        self.user = user
        self.session = session

    # ---- 查询入口 ----
    def stmt(self, entity, columns=None):
        """构造已加范围条件的 Select。"""
        base = select(columns) if columns is not None else select(entity)
        return apply_sales_scope(base, self.user, entity)

    def one(self, entity, record_id):
        """按 id 取单条；不在范围内返回 None（由路由层转 404）。"""
        base = apply_sales_scope_by_id(select(entity), self.user, entity, record_id)
        return self.session.execute(base).scalar_one_or_none()

    def scalars(self, entity):
        """执行范围查询并返回结果列表。"""
        return list(self.session.execute(self.stmt(entity)).scalars().all())

    def count(self, entity) -> int:
        """范围内记录数。"""
        base = self.stmt(entity, columns=func.count()).select_from(entity)
        return int(self.session.execute(base).scalar_one())


def get_identity_client():
    """构造身份客户端（按环境变量在桩 / HTTP 之间切换）。"""
    return build_identity_client(Settings.from_env())


def get_current_user(
    authorization: str | None = Header(default=None),
    x_identity_token: str | None = Header(default=None),
    client=Depends(get_identity_client),
) -> AuthUser:
    """从请求头解析当前用户。

    令牌来源优先级：Authorization 头（Bearer）> X-Identity-Token 头。
    解析失败统一返回 401，不泄露身份模块内部细节。
    """
    raw = authorization or x_identity_token
    if raw:
        stripped = raw.strip()
        if stripped.lower().startswith("bearer "):
            raw = stripped[7:].strip()
    if not raw:
        raise HTTPException(status_code=401, detail="缺少身份令牌")
    try:
        return client.resolve_user(raw)
    except IdentityError as exc:
        raise HTTPException(status_code=401, detail="身份校验失败") from exc


def get_sales_scope(
    user: AuthUser = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> SalesScope:
    """FastAPI 依赖：返回带范围过滤能力的 SalesScope。"""
    return SalesScope(user=user, session=session)
