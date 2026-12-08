"""招商数据读取接口（线索 / 跟进 / 参观 / 报价 / 合同）。

关键约定：
  * 每一处读取都经由 get_sales_scope 依赖拿到的范围过滤，路由不直接查表；
  * 按 id 访问不在范围内的记录统一返回 404，不暴露记录是否存在；
  * 本模块只提供读接口（member_manager 只读，其它角色写接口由其它工单提供）。
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import SalesScope, get_sales_scope
from app.api.schemas import (
    ContractOut,
    FollowUpOut,
    LeadOut,
    QuotationOut,
    ScopeInfo,
    VisitOut,
)
from app.iam.schemas import SALES_REP, SALES_SUPERVISOR
from app.models.sales import POOL_PUBLIC, Contract, FollowUp, Lead, Quotation, Visit
from app.scope.masking import mask_phone

router = APIRouter(prefix="/api/v1/sales", tags=["sales-scope"])


def _visible_owner_ids(scope: SalesScope) -> set:
    """当前用户「按归属可见」的用户 id 集合（顾问=本人，主管=团队）。"""
    role = scope.user.role
    if role == SALES_SUPERVISOR:
        return set(scope.user.team_member_ids)
    if role == SALES_REP:
        return {scope.user.user_id}
    return set()


def _is_public_pool_masked(scope: SalesScope, lead: Lead) -> bool:
    """判断该线索对当前用户是否按「公海脱敏」处理。

    规则：线索在公海（pool_status=public）且不属于当前用户「按归属可见」的集合，
    则只返回企业名 / 行业 / 来源 / 进入公海时间，手机号仅后 4 位明文。
    """
    if scope.user.role not in (SALES_REP, SALES_SUPERVISOR):
        return False
    if lead.pool_status != POOL_PUBLIC:
        return False
    return lead.owner_id not in _visible_owner_ids(scope)


def _lead_payload(scope: SalesScope, lead: Lead) -> dict:
    """线索出参构造：公海脱敏 + 字段收敛。"""
    masked = _is_public_pool_masked(scope, lead)
    data = {
        "id": str(lead.id),
        "org_id": str(lead.org_id),
        "site_id": str(lead.site_id),
        "company_name": lead.company_name,
        "industry": lead.industry,
        "source": lead.source,
        "pool_status": lead.pool_status,
        "pool_entered_at": lead.pool_entered_at,
        "contact_phone": mask_phone(lead.contact_phone) if masked else lead.contact_phone,
        "owner_id": None if masked else (str(lead.owner_id) if lead.owner_id else None),
    }
    if masked:
        # 公海线索只保留白名单字段，不返回归属信息。
        data.pop("org_id")
        data.pop("site_id")
    return data


def _masked_lead_ids(scope: SalesScope, records) -> set:
    """这批子记录里，哪些「所属线索」对当前用户属于公海脱敏。

    子记录本身可能带手机号列（跟进的 contact_phone），若只在线索出参上脱敏，
    顾问就能从子记录接口拿到同一公海线索的完整明文。因此脱敏判定必须按
    「子记录所属线索」来做，而不是按子记录自身的字段。

    查不到所属线索时按脱敏处理（fail-closed）：宁可少给 4 位，也不漏明文。
    """
    lead_ids = {record.lead_id for record in records}
    if not lead_ids:
        return set()
    rows = scope.session.execute(scope.stmt(Lead).where(Lead.id.in_(lead_ids))).scalars().all()
    found = {row.id: row for row in rows}
    masked = set()
    for lead_id in lead_ids:
        lead = found.get(lead_id)
        if lead is None or _is_public_pool_masked(scope, lead):
            masked.add(lead_id)
    return masked


def _child_payload(record, masked_lead_ids: set) -> dict:
    """子记录（跟进 / 参观 / 报价 / 合同）出参。

    公海线索下的子记录：手机号同样只保留后 4 位明文（与 /leads 一致）。
    """
    phone = getattr(record, "contact_phone", None)
    if record.lead_id in masked_lead_ids:
        phone = mask_phone(phone)
    return {
        "id": str(record.id),
        "lead_id": str(record.lead_id),
        "content": getattr(record, "content", None),
        "contact_phone": phone,
        "occurred_at": getattr(record, "occurred_at", None),
        "visited_at": getattr(record, "visited_at", None),
        "visitor_count": getattr(record, "visitor_count", None),
        "note": getattr(record, "note", None),
        "amount_cents": getattr(record, "amount_cents", None),
        "status": getattr(record, "status", None),
        "issued_at": getattr(record, "issued_at", None),
        "signed_at": getattr(record, "signed_at", None),
    }


@router.get("/scope", response_model=ScopeInfo)
def read_scope(scope: SalesScope = Depends(get_sales_scope)) -> ScopeInfo:
    """返回当前请求的范围说明（角色、团队规模、可见线索数）。"""
    return ScopeInfo(
        user_id=str(scope.user.user_id),
        role=scope.user.role,
        org_id=str(scope.user.org_id),
        site_id=str(scope.user.site_id) if scope.user.site_id else None,
        team_size=len(scope.user.team_member_ids),
        visible_leads=scope.count(Lead),
    )


@router.get("/leads", response_model=list[LeadOut])
def list_leads(
    scope: SalesScope = Depends(get_sales_scope),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[LeadOut]:
    """线索列表（范围内）。"""
    leads = scope.scalars(Lead)[:limit]
    return [LeadOut(**_lead_payload(scope, lead)) for lead in leads]


@router.get("/leads/{lead_id}", response_model=LeadOut)
def read_lead(lead_id: uuid.UUID, scope: SalesScope = Depends(get_sales_scope)) -> LeadOut:
    """按 id 读线索；不在范围内统一 404（不暴露记录是否存在）。"""
    lead = scope.one(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    return LeadOut(**_lead_payload(scope, lead))


@router.get("/follow-ups", response_model=list[FollowUpOut])
def list_follow_ups(
    scope: SalesScope = Depends(get_sales_scope),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[FollowUpOut]:
    """跟进记录列表（范围内）。"""
    rows = scope.scalars(FollowUp)[:limit]
    masked = _masked_lead_ids(scope, rows)
    return [FollowUpOut(**_child_payload(row, masked)) for row in rows]


@router.get("/follow-ups/{record_id}", response_model=FollowUpOut)
def read_follow_up(record_id: uuid.UUID, scope: SalesScope = Depends(get_sales_scope)) -> FollowUpOut:
    """按 id 读跟进记录；不在范围内统一 404。"""
    record = scope.one(FollowUp, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    return FollowUpOut(**_child_payload(record, _masked_lead_ids(scope, [record])))


@router.get("/visits", response_model=list[VisitOut])
def list_visits(
    scope: SalesScope = Depends(get_sales_scope),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[VisitOut]:
    """参观记录列表（范围内）。"""
    rows = scope.scalars(Visit)[:limit]
    masked = _masked_lead_ids(scope, rows)
    return [VisitOut(**_child_payload(row, masked)) for row in rows]


@router.get("/visits/{record_id}", response_model=VisitOut)
def read_visit(record_id: uuid.UUID, scope: SalesScope = Depends(get_sales_scope)) -> VisitOut:
    """按 id 读参观记录；不在范围内统一 404。"""
    record = scope.one(Visit, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    return VisitOut(**_child_payload(record, _masked_lead_ids(scope, [record])))


@router.get("/quotations", response_model=list[QuotationOut])
def list_quotations(
    scope: SalesScope = Depends(get_sales_scope),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[QuotationOut]:
    """报价单列表（范围内）。"""
    rows = scope.scalars(Quotation)[:limit]
    masked = _masked_lead_ids(scope, rows)
    return [QuotationOut(**_child_payload(row, masked)) for row in rows]


@router.get("/quotations/{record_id}", response_model=QuotationOut)
def read_quotation(record_id: uuid.UUID, scope: SalesScope = Depends(get_sales_scope)) -> QuotationOut:
    """按 id 读报价单；不在范围内统一 404。"""
    record = scope.one(Quotation, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    return QuotationOut(**_child_payload(record, _masked_lead_ids(scope, [record])))


@router.get("/contracts", response_model=list[ContractOut])
def list_contracts(
    scope: SalesScope = Depends(get_sales_scope),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[ContractOut]:
    """合同列表（范围内）。"""
    rows = scope.scalars(Contract)[:limit]
    masked = _masked_lead_ids(scope, rows)
    return [ContractOut(**_child_payload(row, masked)) for row in rows]


@router.get("/contracts/{record_id}", response_model=ContractOut)
def read_contract(record_id: uuid.UUID, scope: SalesScope = Depends(get_sales_scope)) -> ContractOut:
    """按 id 读合同；不在范围内统一 404。"""
    record = scope.one(Contract, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    return ContractOut(**_child_payload(record, _masked_lead_ids(scope, [record])))
