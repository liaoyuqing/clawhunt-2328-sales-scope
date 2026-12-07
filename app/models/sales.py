"""招商业务模型：线索 / 跟进 / 参观 / 报价 / 合同。

金额一律以「分」存整数（amount_cents）；所有表带软删除 deleted_at。
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AuditMixin, Base, OrgScopedMixin, UUIDPrimaryKeyMixin

POOL_PUBLIC = "public"
POOL_PRIVATE = "private"
CONTRACT_SIGNED = "signed"
CONTRACT_DRAFT = "draft"
QUOTATION_DRAFT = "draft"


class Lead(UUIDPrimaryKeyMixin, OrgScopedMixin, AuditMixin, Base):
    """招商线索。pool_status=public 表示已进入公海。"""

    __tablename__ = "sales_lead"

    company_name: Mapped[str] = mapped_column(String(128), nullable=False)
    industry: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source: Mapped[str | None] = mapped_column(String(64), nullable=True)
    pool_status: Mapped[str] = mapped_column(String(16), nullable=False, default=POOL_PRIVATE, index=True)
    pool_entered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    owner_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True, index=True)
    contact_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    handed_over_to: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True, index=True)
    handed_over_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class FollowUp(UUIDPrimaryKeyMixin, OrgScopedMixin, AuditMixin, Base):
    """跟进记录，挂在线索下面。"""

    __tablename__ = "sales_follow_up"

    lead_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_lead.id"), nullable=False, index=True
    )
    content: Mapped[str] = mapped_column(String(512), nullable=False)
    contact_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    lead: Mapped[Lead] = relationship("Lead", lazy="joined")


class Visit(UUIDPrimaryKeyMixin, OrgScopedMixin, AuditMixin, Base):
    """参观记录，挂在线索下面。"""

    __tablename__ = "sales_visit"

    lead_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_lead.id"), nullable=False, index=True
    )
    visited_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    visitor_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    note: Mapped[str | None] = mapped_column(String(512), nullable=True)

    lead: Mapped[Lead] = relationship("Lead", lazy="joined")


class Quotation(UUIDPrimaryKeyMixin, OrgScopedMixin, AuditMixin, Base):
    """报价单，金额以「分」存整数。"""

    __tablename__ = "sales_quotation"

    lead_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_lead.id"), nullable=False, index=True
    )
    amount_cents: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=QUOTATION_DRAFT)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    note: Mapped[str | None] = mapped_column(String(512), nullable=True)

    lead: Mapped[Lead] = relationship("Lead", lazy="joined")


class Contract(UUIDPrimaryKeyMixin, OrgScopedMixin, AuditMixin, Base):
    """合同，金额以「分」存整数；status=signed 表示已签约。"""

    __tablename__ = "sales_contract"

    lead_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_lead.id"), nullable=False, index=True
    )
    amount_cents: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=CONTRACT_DRAFT, index=True)
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    lead: Mapped[Lead] = relationship("Lead", lazy="joined")
