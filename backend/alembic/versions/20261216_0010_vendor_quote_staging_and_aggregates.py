"""Phase 11b vendor quote rate staging and regional rate aggregate metadata

Revision ID: 20261216_0010
Revises: 20261215_0009
Create Date: 2026-12-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261216_0010"
down_revision: Union[str, None] = "20261215_0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("regional_rates", sa.Column("sample_count", sa.Integer(), nullable=True))
    op.add_column("regional_rates", sa.Column("min_rate", sa.Numeric(12, 2), nullable=True))
    op.add_column("regional_rates", sa.Column("max_rate", sa.Numeric(12, 2), nullable=True))

    op.create_table(
        "vendor_quote_rate_staging",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("quotation_id", sa.Uuid(), nullable=True),
        sa.Column("quote_reference", sa.String(length=120), nullable=False),
        sa.Column("vendor_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("role_code", sa.String(length=80), nullable=False),
        sa.Column("region", sa.String(length=100), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("rate_type", sa.String(length=30), nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("hourly_rate", sa.Numeric(12, 2), nullable=False),
        sa.Column("collection_date", sa.Date(), nullable=False),
        sa.Column("consent_flag", sa.Boolean(), nullable=False),
        sa.Column("review_status", sa.String(length=30), nullable=False),
        sa.Column("reviewed_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["quotation_id"], ["quotations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_vq_staging_org_status", "vendor_quote_rate_staging", ["organization_id", "review_status"])
    op.create_index("ix_vq_staging_bucket", "vendor_quote_rate_staging", ["role_code", "region", "city", "rate_type", "currency"])


def downgrade() -> None:
    op.drop_index("ix_vq_staging_bucket", table_name="vendor_quote_rate_staging")
    op.drop_index("ix_vq_staging_org_status", table_name="vendor_quote_rate_staging")
    op.drop_table("vendor_quote_rate_staging")
    op.drop_column("regional_rates", "max_rate")
    op.drop_column("regional_rates", "min_rate")
    op.drop_column("regional_rates", "sample_count")
