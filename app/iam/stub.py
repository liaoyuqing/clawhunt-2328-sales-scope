"""身份模块接口桩。

桩数据全部为虚构测试数据（app/iam/fixtures/stub_users.json）。
令牌格式：stub:<user_uuid>，解析出该用户在桩数据里的身份与汇报线。
真实身份模块就绪后，把 SALES_SCOPE_IAM_PROVIDER 改成 http 即可切换，
业务代码与查询助手不需要改动。
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path

from app.iam.schemas import AuthUser, IdentityError

FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "stub_users.json"


class StubIdentityClient:
    """离线身份桩。"""

    def __init__(self, fixture_path: Path | None = None) -> None:
        self.fixture_path = Path(fixture_path or FIXTURE_PATH)
        raw = json.loads(self.fixture_path.read_text(encoding="utf-8"))
        self.users: dict[str, dict] = {u["id"]: u for u in raw["users"]}

    # ---- 协议实现 ----
    def resolve_user(self, token: str) -> AuthUser:
        if not token:
            raise IdentityError("缺少身份令牌")
        raw_token = token.strip()
        if raw_token.lower().startswith("stub:"):
            raw_token = raw_token.split(":", 1)[1]
        try:
            user_id = str(uuid.UUID(raw_token))
        except (ValueError, AttributeError) as exc:
            raise IdentityError("令牌格式非法") from exc
        record = self.users.get(user_id)
        if record is None:
            raise IdentityError("身份模块没有该用户")
        reports_to = record.get("reports_to")
        return AuthUser(
            user_id=uuid.UUID(record["id"]),
            org_id=uuid.UUID(record["org_id"]),
            site_id=uuid.UUID(record["site_id"]) if record.get("site_id") else None,
            role=record["role"],
            department_id=record.get("department_id"),
            reports_to=uuid.UUID(reports_to) if reports_to else None,
            display_name=record.get("display_name", ""),
            team_member_ids=tuple(self.team_members_for(uuid.UUID(record["id"]))),
        )

    def team_members(self, user: AuthUser) -> tuple:
        return tuple(self.team_members_for(user.user_id))

    # ---- 内部：按汇报线展开团队 ----
    def team_members_for(self, user_id: uuid.UUID) -> list[str]:
        members = [str(user_id)]
        changed = True
        while changed:
            changed = False
            for record in self.users.values():
                reports_to = record.get("reports_to")
                if not reports_to:
                    continue
                if str(reports_to) in members and record["id"] not in members:
                    members.append(record["id"])
                    changed = True
        return members
