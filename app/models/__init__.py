"""业务模型统一导出（Alembic autogenerate 需要在这里看到全部表）。"""
from app.models.base import AuditMixin, Base, OrgScopedMixin, UUIDPrimaryKeyMixin
from app.models.sales import (
    CONTRACT_SIGNED,
    POOL_PRIVATE,
    POOL_PUBLIC,
    Contract,
    FollowUp,
    Lead,
    Quotation,
    Visit,
)

__all__ = [
    "AuditMixin",
    "Base",
    "OrgScopedMixin",
    "UUIDPrimaryKeyMixin",
    "Contract",
    "FollowUp",
    "Lead",
    "Quotation",
    "Visit",
    "POOL_PUBLIC",
    "POOL_PRIVATE",
    "CONTRACT_SIGNED",
]
