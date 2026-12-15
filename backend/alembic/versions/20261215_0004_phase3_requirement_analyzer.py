"""Phase 3 requirement analyzer fields on project_requirements

Revision ID: 20261215_0004
Revises: 20261215_0003
Create Date: 2026-12-15

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261215_0004"
down_revision: Union[str, None] = "20261215_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")

    op.add_column("project_requirements", sa.Column("raw_description", sa.Text(), nullable=True))
    op.add_column(
        "project_requirements",
        sa.Column(
            "functional_requirements",
            json_type,
            nullable=False,
            server_default="[]",
        ),
    )
    op.add_column(
        "project_requirements",
        sa.Column(
            "non_functional_requirements",
            json_type,
            nullable=False,
            server_default="[]",
        ),
    )
    op.add_column(
        "project_requirements",
        sa.Column("user_roles", json_type, nullable=False, server_default="[]"),
    )
    op.add_column(
        "project_requirements",
        sa.Column("performance_requirements", sa.String(length=120), nullable=True),
    )
    op.add_column(
        "project_requirements",
        sa.Column("scalability", sa.String(length=120), nullable=True),
    )
    op.add_column(
        "project_requirements",
        sa.Column("maintenance_requirements", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "project_requirements",
        sa.Column("missing_fields", json_type, nullable=False, server_default="[]"),
    )
    op.add_column(
        "project_requirements",
        sa.Column("follow_up_questions", json_type, nullable=False, server_default="[]"),
    )
    op.add_column(
        "project_requirements",
        sa.Column(
            "analyzer_provider",
            sa.String(length=50),
            nullable=False,
            server_default="rules_only",
        ),
    )


def downgrade() -> None:
    op.drop_column("project_requirements", "analyzer_provider")
    op.drop_column("project_requirements", "follow_up_questions")
    op.drop_column("project_requirements", "missing_fields")
    op.drop_column("project_requirements", "maintenance_requirements")
    op.drop_column("project_requirements", "scalability")
    op.drop_column("project_requirements", "performance_requirements")
    op.drop_column("project_requirements", "user_roles")
    op.drop_column("project_requirements", "non_functional_requirements")
    op.drop_column("project_requirements", "functional_requirements")
    op.drop_column("project_requirements", "raw_description")
