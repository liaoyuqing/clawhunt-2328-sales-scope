"""招商数据范围控制（行级过滤 + 列级脱敏 + 字段级收敛）。"""
from app.scope.masking import mask_phone, mask_public_lead, public_lead_fields
from app.scope.policy import ScopePolicy, build_policy
from app.scope.query import (
    SCOPED_ENTITIES,
    ScopeError,
    apply_sales_scope,
    apply_sales_scope_by_id,
    is_public_pool_lead,
    scoped_lead_ids,
)

__all__ = [
    "apply_sales_scope",
    "apply_sales_scope_by_id",
    "scoped_lead_ids",
    "is_public_pool_lead",
    "SCOPED_ENTITIES",
    "ScopeError",
    "ScopePolicy",
    "build_policy",
    "mask_phone",
    "mask_public_lead",
    "public_lead_fields",
]
