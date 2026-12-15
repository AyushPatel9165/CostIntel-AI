"""Phase 10 project reports and user preferences

Revision ID: 20261215_0009
Revises: 20261215_0008
Create Date: 2026-12-15

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261215_0009"
down_revision: Union[str, None] = "20261215_0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "llm_consent_default",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "default_region",
            sa.String(length=100),
            nullable=False,
            server_default="India",
        ),
    )
    op.add_column(
        "users",
        sa.Column("default_city", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column(
            "default_rate_type",
            sa.String(length=50),
            nullable=False,
            server_default="agency",
        ),
    )

    op.create_table(
        "project_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("estimate_id", sa.Uuid(), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("report_format", sa.String(length=10), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("stored_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("uses_demo_data", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("confidence_level", sa.String(length=30), nullable=False, server_default="low"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["estimate_id"], ["cost_estimates.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_project_reports_organization_id", "project_reports", ["organization_id"])
    op.create_index("ix_project_reports_project_id", "project_reports", ["project_id"])
    op.create_index(
        "ix_project_reports_org_proj", "project_reports", ["organization_id", "project_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_project_reports_org_proj", table_name="project_reports")
    op.drop_index("ix_project_reports_project_id", table_name="project_reports")
    op.drop_index("ix_project_reports_organization_id", table_name="project_reports")
    op.drop_table("project_reports")

    op.drop_column("users", "default_rate_type")
    op.drop_column("users", "default_city")
    op.drop_column("users", "default_region")
    op.drop_column("users", "llm_consent_default")
