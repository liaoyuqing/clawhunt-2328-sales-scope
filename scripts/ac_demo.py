#!/usr/bin/env python
"""AC 逐条演示：跑真实接口，打印每条验收标准的实测结果。

用法（在仓库根目录执行）：
    python scripts/ac_demo.py

输出即交付正文引用的实测片段：AC2 越权 404 / AC3 公海手机号后 4 位 / AC4 跨 org 空结果，
外加顾问列表与范围说明。所有数据为虚构测试数据。
"""
from __future__ import annotations

import os
import sys

os.environ.setdefault("SALES_SCOPE_DATABASE_URL", "sqlite+pysqlite:///:memory:")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.api.deps import SalesScope, get_sales_scope  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402
from tests.conftest import ORG_B, REP_1, SITE_A1, make_user  # noqa: E402
from tests.dataset import build_dataset  # noqa: E402


def main() -> int:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        data = build_dataset(session)

        def _rep_scope():
            user = make_user("sales_rep", user_id=REP_1, site_id=SITE_A1, team_member_ids=(REP_1,))
            return SalesScope(user=user, session=session)

        app.dependency_overrides[get_sales_scope] = _rep_scope
        with TestClient(app) as client:
            print("### 顾问视角（sales_rep）范围说明")
            resp = client.get("/api/v1/sales/scope")
            print(resp.status_code, resp.json())
            print()

            print("### 顾问线索列表（只含本人名下 + 公海）")
            resp = client.get("/api/v1/sales/leads")
            for row in resp.json():
                print(
                    "  company={company_name!r} pool_status={pool_status!r} "
                    "phone={contact_phone!r} owner_id={owner_id!r}".format(**row)
                )
            print()

            print("### AC2 顾问按 id 请求他人名下线索")
            resp = client.get(f"/api/v1/sales/leads/{data['other'].id}")
            print("  GET 他人线索 ->", resp.status_code, resp.json())
            resp = client.get(f"/api/v1/sales/follow-ups/{data['fu_other'].id}")
            print("  GET 他人跟进 ->", resp.status_code, resp.json())
            import uuid

            resp = client.get(f"/api/v1/sales/leads/{uuid.uuid4()}")
            print("  GET 不存在 id ->", resp.status_code, resp.json())
            print()

            print("### AC3 公海线索手机号")
            rows = client.get("/api/v1/sales/leads").json()
            public_row = [r for r in rows if r["pool_status"] == "public"][0]
            raw = data["public"].contact_phone
            print("  库中明文      :", raw)
            print("  接口返回      :", public_row["contact_phone"])
            print("  后 4 位明文    :", public_row["contact_phone"][-4:])
            print("  其余是否全星号 :", set(public_row["contact_phone"][:-4]) == {"*"})
            print("  owner_id 是否暴露:", public_row["owner_id"])
            print()

            print("### AC4 跨 org 查询")
        app.dependency_overrides.clear()

        # 换成乙 org 的系统管理员
        def _admin_b_scope():
            user = make_user("sys_admin", user_id=REP_1, org_id=ORG_B, site_id=SITE_A1)
            return SalesScope(user=user, session=session)

        app.dependency_overrides[get_sales_scope] = _admin_b_scope
        with TestClient(app) as client:
            for path_ in (
                "/api/v1/sales/leads",
                "/api/v1/sales/follow-ups",
                "/api/v1/sales/visits",
                "/api/v1/sales/quotations",
                "/api/v1/sales/contracts",
            ):
                resp = client.get(path_)
                print(f"  乙 org 管理员 GET {path_} -> {resp.status_code} 共 {len(resp.json())} 条")
            names = [r["company_name"] for r in client.get("/api/v1/sales/leads").json()]
            print("  乙 org 管理员看到的线索:", names)
        app.dependency_overrides.clear()

    engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
