"""核心：SQLAlchemy 查询助手 apply_sales_scope(stmt, user, entity)。

所有线索 / 跟进 / 参观 / 报价 / 合同的读取都必须经过它。
过滤器用「子查询 + EXISTS」实现，不依赖 ORM relationship 的懒加载，避免绕过范围。
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Select, and_, exists, or_, select

from app.iam.schemas import AuthUser
from app.models.sales import CONTRACT_SIGNED, POOL_PUBLIC, Contract, FollowUp, Lead, Quotation, Visit
from app.scope.policy import ScopePolicy, build_policy

SCOPED_ENTITIES = ("lead", "follow_up", "visit", "quotation", "contract")
ENTITY_MODELS = {
    "lead": Lead,
    "follow_up": FollowUp,
    "visit": Visit,
    "quotation": Quotation,
    "contract": Contract,
}


class ScopeError(ValueError):
    """实体类型不受支持。"""


def _model_of(entity: Any) -> Any:
    """把实体名或模型类统一成模型类。"""
    if isinstance(entity, str):
        key = entity.lower()
        if key not in ENTITY_MODELS:
            raise ScopeError("不支持的实体类型")
        return ENTITY_MODELS[key]
    return entity


def _signed_contract_exists() -> Any:
    """EXISTS(该线索下有已签约合同) —— 判断「签约企业」。"""
    return exists(
        select(Contract.id).where(
            and_(
                Contract.lead_id == Lead.id,
                Contract.status == CONTRACT_SIGNED,
                Contract.deleted_at.is_(None),
            )
        )
    )


def _lead_conditions(policy: ScopePolicy) -> list:
    """线索级可见条件（作用在 Lead 的列上）。"""
    if policy.include_all_in_org:
        return [Lead.id.isnot(None)]
    if policy.include_all_in_site:
        return [Lead.site_id == policy.site_id]
    if policy.include_handover_only:
        # 会员经理：只读已交接给本人的**签约企业**相关线索。
        handover = Lead.handed_over_to == policy.owner_ids[0] if policy.owner_ids else Lead.id.is_(None)
        return [handover, _signed_contract_exists()]
    if policy.include_public_pool:
        return [or_(Lead.owner_id.in_(policy.owner_ids), Lead.pool_status == POOL_PUBLIC)]
    return [Lead.owner_id.in_(policy.owner_ids)]


def _scope_stmt(stmt: Select, policy: ScopePolicy, entity: Any) -> Select:
    """按实体类型拼装范围条件。"""
    model = _model_of(entity)

    # 0) 软删除过滤：deleted_at 非空的记录视为已删除，不可见。
    stmt = stmt.where(model.deleted_at.is_(None))

    # 1) 跨 org 一律不可见（所有角色、所有实体）。
    stmt = stmt.where(model.org_id == policy.org_id)

    # 2) 行级范围。
    if policy.include_all_in_org:
        return stmt

    lead_conditions = _lead_conditions(policy)

    if model is Lead:
        return stmt.where(and_(*lead_conditions))

    # 子实体（跟进 / 参观 / 报价 / 合同）挂在线索下面：所属线索在范围内才可见。
    lead_id_col = model.lead_id
    sub = select(Lead.id).where(and_(Lead.id == lead_id_col, *lead_conditions))
    if policy.include_handover_only:
        if model is Contract:
            # 会员经理：合同本身必须是已签约状态。
            stmt = stmt.where(model.status == CONTRACT_SIGNED)
        else:
            # 跟进 / 参观 / 报价不属于「签约企业相关」，会员经理一律不可见。
            sub = sub.where(and_(Lead.id.is_(None)))
    return stmt.where(exists(sub))


def apply_sales_scope(stmt: Select, user: AuthUser, entity: Any) -> Select:
    """把招商数据范围条件应用到查询上。

    参数：
      stmt    待过滤的 Select 语句
      user    当前用户（身份模块给出的 AuthUser）
      entity  实体类型：lead / follow_up / visit / quotation / contract，或模型类
    返回：附加了范围条件的 Select 语句（软删除 + org 隔离 + 行级范围）。
    """
    policy = build_policy(user)
    return _scope_stmt(stmt, policy, entity)


def apply_sales_scope_by_id(stmt: Select, user: AuthUser, entity: Any, record_id: uuid.UUID) -> Select:
    """按 id 取单条记录时的范围过滤：越权时结果为空，由接口层统一转 404。"""
    stmt = apply_sales_scope(stmt, user, entity)
    model = _model_of(entity)
    return stmt.where(model.id == record_id)


def scoped_lead_ids(user: AuthUser) -> Select:
    """当前用户可见的线索 id 子查询（供上层做计数等）。"""
    return apply_sales_scope(select(Lead.id), user, "lead")


def is_public_pool_lead(lead: Lead) -> bool:
    """该线索是否处于公海。"""
    return lead.pool_status == POOL_PUBLIC
