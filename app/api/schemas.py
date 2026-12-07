"""接口出参模型。字段收敛在响应层完成，避免把不该出的字段带出去。"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class LeadOut(BaseModel):
    """线索出参。

    contact_phone 在公海场景下已是脱敏值（仅后 4 位明文）；
    公海线索不返回 owner_id / org_id / site_id（不暴露归属信息）。
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    org_id: str | None = None
    site_id: str | None = None
    company_name: str
    industry: str | None = None
    source: str | None = None
    pool_status: str
    pool_entered_at: datetime | None = None
    contact_phone: str | None = None
    owner_id: str | None = None


class FollowUpOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    lead_id: str
    content: str | None = None
    contact_phone: str | None = None
    occurred_at: datetime | None = None


class VisitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    lead_id: str
    visited_at: datetime | None = None
    visitor_count: int | None = None
    note: str | None = None


class QuotationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    lead_id: str
    amount_cents: int | None = None
    status: str | None = None
    issued_at: datetime | None = None
    note: str | None = None


class ContractOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    lead_id: str
    amount_cents: int | None = None
    status: str | None = None
    signed_at: datetime | None = None


class ScopeInfo(BaseModel):
    """当前请求的范围说明（便于自检与排查）。"""

    user_id: str
    role: str
    org_id: str
    site_id: str | None = None
    team_size: int
    visible_leads: int
