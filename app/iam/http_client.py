"""真实身份模块（S2-IAM）HTTP 客户端。

对接点（由身份模块提供，本单只消费，不实现）：
  GET {base}/api/v1/iam/users/me                 -> 当前用户档案
  GET {base}/api/v1/iam/users/{user_id}/team     -> 团队成员 id 集合

两个接口都带 Authorization 头；服务间令牌从环境变量读取，不落盘。
"""
from __future__ import annotations

import uuid

import httpx

from app.iam.schemas import AuthUser, IdentityError


class HttpIdentityClient:
    """HTTP 实现的身份客户端。"""

    def __init__(self, base_url: str, token: str = "", timeout_seconds: float = 5.0) -> None:
        self.base_url = (base_url or "").rstrip("/")
        self.token = token
        self.timeout_seconds = timeout_seconds

    def _headers(self, token: str | None = None) -> dict:
        headers = {"accept": "application/json"}
        bearer = token if token is not None else self.token
        if bearer:
            headers["authorization"] = "Bearer " + bearer
        return headers

    def resolve_user(self, token: str) -> AuthUser:
        if not self.base_url:
            raise IdentityError("未配置身份模块地址")
        try:
            resp = httpx.get(
                self.base_url + "/api/v1/iam/users/me",
                headers=self._headers(token),
                timeout=self.timeout_seconds,
            )
        except httpx.HTTPError as exc:
            raise IdentityError("身份模块不可达") from exc
        if resp.status_code != 200:
            raise IdentityError("身份模块返回异常状态")
        data = resp.json()
        user_id = uuid.UUID(str(data["id"]))
        reports_to = data.get("reports_to_user_id")
        return AuthUser(
            user_id=user_id,
            org_id=uuid.UUID(str(data["org_id"])),
            site_id=uuid.UUID(str(data["site_id"])) if data.get("site_id") else None,
            role=data["role"],
            department_id=data.get("department_id"),
            reports_to=uuid.UUID(str(reports_to)) if reports_to else None,
            display_name=data.get("display_name", ""),
            team_member_ids=tuple(self._team(user_id, token)),
        )

    def team_members(self, user: AuthUser) -> tuple:
        return tuple(self._team(user.user_id, None))

    def _team(self, user_id: uuid.UUID, token: str | None) -> list:
        resp = httpx.get(
            self.base_url + "/api/v1/iam/users/" + str(user_id) + "/team",
            headers=self._headers(token),
            timeout=self.timeout_seconds,
        )
        if resp.status_code != 200:
            return [str(user_id)]
        data = resp.json()
        members = data.get("member_ids") or data.get("members") or []
        return [str(m) for m in members] or [str(user_id)]
