"""接口层测试：FastAPI 依赖 get_sales_scope + 路由的 404 / 脱敏行为。"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.deps import SalesScope, get_sales_scope
from app.main import app
from tests.conftest import REP_1, SITE_A1, make_user
from tests.dataset import build_dataset


@pytest.fixture()
def api():
    """返回 (client, dataset)：把 get_sales_scope 依赖替换成固定会话与固定身份。"""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from sqlalchemy.pool import StaticPool

    from app.models import Base

    eng = create_engine(
        "sqlite+pysqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(eng)
    with Session(eng) as session:
        data = build_dataset(session)

        def _fake_scope():
            user = make_user("sales_rep", user_id=REP_1, site_id=SITE_A1, team_member_ids=(REP_1,))
            return SalesScope(user=user, session=session)

        app.dependency_overrides[get_sales_scope] = _fake_scope
        with TestClient(app) as client:
            yield client, data
        app.dependency_overrides.clear()
    eng.dispose()


def test_api_healthz(api):
    """存活探针不返回业务数据。"""
    client, _ = api
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_api_list_leads_respects_scope(api):
    """顾问列表只返回本人名下 + 公海线索。"""
    client, _ = api
    resp = client.get("/api/v1/sales/leads")
    assert resp.status_code == 200
    names = {row["company_name"] for row in resp.json()}
    assert "虚构企业甲一" in names
    assert "虚构企业公海" in names
    assert "虚构企业甲二" not in names
    assert "虚构企业乙租户" not in names


def test_api_get_other_owner_lead_returns_404(api):
    """AC2 接口层：顾问按 id 请求他人名下线索 → 404（不暴露记录是否存在）。"""
    client, data = api
    resp = client.get(f"/api/v1/sales/leads/{data['other'].id}")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "记录不存在"


def test_api_get_nonexistent_lead_returns_404(api):
    """AC2 边界：不存在的 id 与越权 id 返回完全一致的 404 响应。"""
    import uuid

    client, data = api
    forbidden = client.get(f"/api/v1/sales/leads/{data['other'].id}")
    missing = client.get(f"/api/v1/sales/leads/{uuid.uuid4()}")
    assert forbidden.status_code == missing.status_code == 404
    assert forbidden.json() == missing.json()


def test_api_public_pool_phone_masked(api):
    """AC3 接口层：公海线索返回的手机号只有后 4 位明文。"""
    client, _ = api
    resp = client.get("/api/v1/sales/leads")
    assert resp.status_code == 200
    public_rows = [r for r in resp.json() if r["company_name"] == "虚构企业公海"]
    assert public_rows, "公海线索应当对顾问可见"
    row = public_rows[0]
    phone = row["contact_phone"]
    assert phone is not None
    assert phone.endswith("9876")
    assert set(phone[:-4]) == {"*"}
    assert row["owner_id"] is None, "公海线索不暴露归属"


def test_api_own_lead_phone_plain(api):
    """AC3 边界：本人名下线索手机号不脱敏。"""
    client, _ = api
    resp = client.get("/api/v1/sales/leads")
    rows = [r for r in resp.json() if r["company_name"] == "虚构企业甲一"]
    assert rows
    assert rows[0]["contact_phone"] == "000-0000-1111"


def test_api_scope_info(api):
    """范围说明接口返回角色与可见线索数。"""
    client, _ = api
    resp = client.get("/api/v1/sales/scope")
    assert resp.status_code == 200
    body = resp.json()
    assert body["role"] == "sales_rep"
    assert body["visible_leads"] >= 2


def test_api_children_endpoints_return_scoped_rows(api):
    """跟进 / 参观 / 报价 / 合同列表都走范围过滤。"""
    client, data = api
    fu = client.get("/api/v1/sales/follow-ups")
    assert fu.status_code == 200
    contents = {row["content"] for row in fu.json()}
    assert "虚构跟进甲一" in contents
    assert "虚构跟进公海" in contents
    assert "虚构跟进甲二" not in contents

    for path_ in (
        "/api/v1/sales/visits",
        "/api/v1/sales/quotations",
        "/api/v1/sales/contracts",
    ):
        resp = client.get(path_)
        assert resp.status_code == 200, path_
        assert isinstance(resp.json(), list)


def test_api_child_by_id_out_of_scope_returns_404(api):
    """AC2 延伸：他人名下的跟进 / 报价 / 合同按 id 访问也是 404。"""
    client, data = api
    for path_, record in (
        ("/api/v1/sales/follow-ups", data["fu_other"]),
        ("/api/v1/sales/quotations", data["q_other"]),
        ("/api/v1/sales/contracts", data["c_other"]),
    ):
        resp = client.get(f"{path_}/{record.id}")
        assert resp.status_code == 404, path_


def test_api_missing_token_returns_401():
    """未带身份令牌 → 401，不泄露身份模块内部细节。"""
    with TestClient(app) as c:
        resp = c.get("/api/v1/sales/leads")
    assert resp.status_code == 401
    assert resp.json()["detail"] == "缺少身份令牌"


def test_api_invalid_token_returns_401():
    """身份令牌无法解析 → 401。"""
    with TestClient(app) as c:
        resp = c.get("/api/v1/sales/leads", headers={"X-Identity-Token": "not-a-uuid"})
    assert resp.status_code == 401
    assert resp.json()["detail"] == "身份校验失败"


def test_api_stub_token_resolves_identity():
    """身份模块接口桩：stub 令牌可解析出角色与团队（对接点自检）。"""
    from app.iam.stub import StubIdentityClient

    client = StubIdentityClient()
    user = client.resolve_user("10000000-0000-4000-8000-000000000004")
    assert user.role == "sales_supervisor"
    assert user.team_member_ids


# ───────── 返修 1：公海线索下的子记录同样脱敏（AC3 覆盖面缺陷） ─────────


def test_api_follow_up_list_masks_public_pool_phone(api):
    """返修回归：顾问从 /follow-ups 列表读公海线索下的跟进，手机号只有后 4 位明文。

    这条曾经是真缺陷：脱敏只做在 /leads 上，子记录接口直接透出明文，
    同一公海线索的手机号可以从 /follow-ups 绕过 mask_phone 拿到。
    """
    client, data = api
    raw = data["public"].contact_phone
    resp = client.get("/api/v1/sales/follow-ups")
    assert resp.status_code == 200
    rows = [r for r in resp.json() if r["content"] == "虚构跟进公海"]
    assert rows, "公海线索下的跟进应当对顾问可见"
    phone = rows[0]["contact_phone"]
    assert phone is not None
    assert raw not in phone, "子记录不得返回公海线索的完整手机号"
    assert phone.endswith(raw[-4:])
    assert set(phone[:-4]) == {"*"}


def test_api_follow_up_by_id_masks_public_pool_phone(api):
    """返修回归：顾问按 id 读公海线索下的跟进，手机号同样只有后 4 位明文。"""
    client, data = api
    raw = data["public"].contact_phone
    resp = client.get(f"/api/v1/sales/follow-ups/{data['fu_public'].id}")
    assert resp.status_code == 200
    phone = resp.json()["contact_phone"]
    assert phone is not None
    assert raw not in phone, "按 id 读子记录同样不得返回完整手机号"
    assert phone.endswith(raw[-4:])
    assert set(phone[:-4]) == {"*"}


def test_api_follow_up_own_lead_phone_not_masked(api):
    """返修边界：本人名下线索下的跟进，手机号不脱敏（脱敏只针对公海）。"""
    client, data = api
    resp = client.get(f"/api/v1/sales/follow-ups/{data['fu_own'].id}")
    assert resp.status_code == 200
    assert resp.json()["contact_phone"] == data["fu_own"].contact_phone
