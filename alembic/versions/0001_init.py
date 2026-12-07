"""Alembic 迁移脚本模板。"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0001_init"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sales_lead",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("company_name", sa.String(length=128), nullable=False),
        sa.Column("industry", sa.String(length=64), nullable=True),
        sa.Column("source", sa.String(length=64), nullable=True),
        sa.Column("pool_status", sa.String(length=16), nullable=False),
        sa.Column("pool_entered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("owner_id", sa.Uuid(), nullable=True),
        sa.Column("contact_name", sa.String(length=64), nullable=True),
        sa.Column("contact_phone", sa.String(length=32), nullable=True),
        sa.Column("handed_over_to", sa.Uuid(), nullable=True),
        sa.Column("handed_over_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sales_lead_org_id", "sales_lead", ["org_id"])
    op.create_index("ix_sales_lead_site_id", "sales_lead", ["site_id"])
    op.create_index("ix_sales_lead_deleted_at", "sales_lead", ["deleted_at"])
    op.create_index("ix_sales_lead_pool_status", "sales_lead", ["pool_status"])
    op.create_index("ix_sales_lead_owner_id", "sales_lead", ["owner_id"])
    op.create_index("ix_sales_lead_handed_over_to", "sales_lead", ["handed_over_to"])

    op.create_table(
        "sales_follow_up",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("lead_id", sa.Uuid(), nullable=False),
        sa.Column("content", sa.String(length=512), nullable=False),
        sa.Column("contact_phone", sa.String(length=32), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["lead_id"], ["sales_lead.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sales_follow_up_org_id", "sales_follow_up", ["org_id"])
    op.create_index("ix_sales_follow_up_site_id", "sales_follow_up", ["site_id"])
    op.create_index("ix_sales_follow_up_deleted_at", "sales_follow_up", ["deleted_at"])
    op.create_index("ix_sales_follow_up_lead_id", "sales_follow_up", ["lead_id"])

    op.create_table(
        "sales_visit",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("lead_id", sa.Uuid(), nullable=False),
        sa.Column("visited_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("visitor_count", sa.Integer(), nullable=False),
        sa.Column("note", sa.String(length=512), nullable=True),
        sa.ForeignKeyConstraint(["lead_id"], ["sales_lead.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sales_visit_org_id", "sales_visit", ["org_id"])
    op.create_index("ix_sales_visit_site_id", "sales_visit", ["site_id"])
    op.create_index("ix_sales_visit_deleted_at", "sales_visit", ["deleted_at"])
    op.create_index("ix_sales_visit_lead_id", "sales_visit", ["lead_id"])

    op.create_table(
        "sales_quotation",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("lead_id", sa.Uuid(), nullable=False),
        sa.Column("amount_cents", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("note", sa.String(length=512), nullable=True),
        sa.ForeignKeyConstraint(["lead_id"], ["sales_lead.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sales_quotation_org_id", "sales_quotation", ["org_id"])
    op.create_index("ix_sales_quotation_site_id", "sales_quotation", ["site_id"])
    op.create_index("ix_sales_quotation_deleted_at", "sales_quotation", ["deleted_at"])
    op.create_index("ix_sales_quotation_lead_id", "sales_quotation", ["lead_id"])

    op.create_table(
        "sales_contract",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("lead_id", sa.Uuid(), nullable=False),
        sa.Column("amount_cents", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("signed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["lead_id"], ["sales_lead.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sales_contract_org_id", "sales_contract", ["org_id"])
    op.create_index("ix_sales_contract_site_id", "sales_contract", ["site_id"])
    op.create_index("ix_sales_contract_deleted_at", "sales_contract", ["deleted_at"])
    op.create_index("ix_sales_contract_lead_id", "sales_contract", ["lead_id"])
    op.create_index("ix_sales_contract_status", "sales_contract", ["status"])


def downgrade() -> None:
    op.drop_table("sales_contract")
    op.drop_table("sales_quotation")
    op.drop_table("sales_visit")
    op.drop_table("sales_follow_up")
    op.drop_table("sales_lead")
