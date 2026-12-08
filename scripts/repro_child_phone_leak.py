"""返修复现脚本：确认子记录接口是否泄漏公海线索的完整手机号。

用法（仓库根目录）：
    python scripts/repro_child_phone_leak.py

退出码：0 = 未发现泄漏（已修复）；1 = 发现泄漏（存在越权）。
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
from tests.conftest import REP_1, SITE_A1, make_user  # noqa: E402
from tests.dataset import build_dataset  # noqa: E402


def main() -> int:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    leaks = 0
    with Session(engine) as session:
        data = build_dataset(session)

        def _rep_scope():
            user = make_user("sales_rep", user_id=REP_1, site_id=SITE_A1, team_member_ids=(REP_1,))
            return SalesScope(user=user, session=session)

        app.dependency_overrides[get_sales_scope] = _rep_scope
        with TestClient(app) as client:
            raw = data["public"].contact_phone
            print("公海线索库中明文手机号:", raw)

            leads = client.get("/api/v1/sales/leads").json()
            public_lead = [r for r in leads if r["pool_status"] == "public"][0]
            print("GET /leads           ->", public_lead["contact_phone"])
            if raw in (public_lead["contact_phone"] or ""):
                leaks += 1
                print("  [LEAK] /leads 返回了完整明文")

            fus = client.get("/api/v1/sales/follow-ups").json()
            fu_public = [r for r in fus if r["content"] == "虚构跟进公海"]
            assert fu_public, "公海线索下的跟进应当对顾问可见"
            got_list = fu_public[0]["contact_phone"]
            print("GET /follow-ups      ->", got_list)
            if got_list and raw in got_list:
                leaks += 1
                print("  [LEAK] /follow-ups 列表返回了完整明文")

            by_id = client.get("/api/v1/sales/follow-ups/" + str(data["fu_public"].id)).json()
            got_one = by_id["contact_phone"]
            print("GET /follow-ups/{id} ->", got_one)
            if got_one and raw in got_one:
                leaks += 1
                print("  [LEAK] /follow-ups/{id} 返回了完整明文")
        app.dependency_overrides.clear()
    engine.dispose()
    print()
    print("泄漏点数量:", leaks)
    return 0 if leaks == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
