"""Phase 2 costing tables

Revision ID: 20261215_0002
Revises: 20261215_0001
Create Date: 2026-12-15

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261215_0002"
down_revision: Union[str, None] = "20261215_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    rate_type_enum = sa.Enum(
        "employee", "freelancer", "agency", "consulting", "enterprise", name="rate_type"
    )
    json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")

    op.create_table(
        "pricing_sources",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("source_type", sa.String(length=80), nullable=False),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("license", sa.String(length=120), nullable=True),
        sa.Column("region", sa.String(length=100), nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("collection_date", sa.Date(), nullable=False),
        sa.Column("verification_status", sa.String(length=50), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )

    op.create_table(
        "developer_roles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_developer_roles_code", "developer_roles", ["code"], unique=True)

    op.create_table(
        "regional_rates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("role_id", sa.Uuid(), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("region", sa.String(length=100), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("rate_type", rate_type_enum, nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("hourly_rate", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("annual_salary", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("effective_date", sa.Date(), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["developer_roles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_id"], ["pricing_sources.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "role_id", "region", "city", "rate_type", "currency", name="uq_regional_rate_lookup"
        ),
    )
    op.create_index("ix_regional_rates_role_id", "regional_rates", ["role_id"], unique=False)
    op.create_index("ix_regional_rates_source_id", "regional_rates", ["source_id"], unique=False)
    op.create_index(
        "ix_regional_rates_lookup",
        "regional_rates",
        ["region", "city", "rate_type", "currency"],
        unique=False,
    )

    op.create_table(
        "estimation_config",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("config_key", sa.String(length=100), nullable=False),
        sa.Column("value", sa.Numeric(precision=12, scale=4), nullable=False),
        sa.Column("unit", sa.String(length=40), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("justification", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("config_key"),
    )
    op.create_index("ix_estimation_config_config_key", "estimation_config", ["config_key"], unique=True)

    op.create_table(
        "project_requirements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("category", sa.String(length=120), nullable=False),
        sa.Column("business_objective", sa.Text(), nullable=True),
        sa.Column("modules", json_type, nullable=False),
        sa.Column("integrations", json_type, nullable=False),
        sa.Column("security_level", sa.String(length=50), nullable=False),
        sa.Column("complexity_level", sa.String(length=50), nullable=False),
        sa.Column("data_volume", sa.String(length=50), nullable=False),
        sa.Column("availability_tier", sa.String(length=50), nullable=False),
        sa.Column("deployment_type", sa.String(length=50), nullable=False),
        sa.Column("rate_type", sa.String(length=50), nullable=False),
        sa.Column("region", sa.String(length=100), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_project_requirements_organization_id", "project_requirements", ["organization_id"])
    op.create_index("ix_project_requirements_project_id", "project_requirements", ["project_id"])

    op.create_table(
        "project_modules",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("requirement_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("complexity", sa.String(length=50), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requirement_id"], ["project_requirements.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_project_modules_project_id", "project_modules", ["project_id"])
    op.create_index("ix_project_modules_requirement_id", "project_modules", ["requirement_id"])

    op.create_table(
        "tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("module_id", sa.Uuid(), nullable=True),
        sa.Column("role_id", sa.Uuid(), nullable=True),
        sa.Column("role_code", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("complexity", sa.String(length=50), nullable=False),
        sa.Column("estimated_hours", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("hourly_rate", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("risk_allowance_hours", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("infrastructure_requirement", sa.String(length=255), nullable=True),
        sa.Column("dependencies", json_type, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["module_id"], ["project_modules.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["role_id"], ["developer_roles.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_tasks_module_id", "tasks", ["module_id"])
    op.create_index("ix_tasks_project_id", "tasks", ["project_id"])

    op.create_table(
        "cost_estimates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("requirement_id", sa.Uuid(), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("engine_version", sa.String(length=40), nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("region", sa.String(length=100), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("rate_type", sa.String(length=50), nullable=False),
        sa.Column("confidence_level", sa.String(length=30), nullable=False),
        sa.Column("data_coverage_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("uses_demo_rates", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("missing_rates_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("warnings", json_type, nullable=False),
        sa.Column("scenarios", json_type, nullable=False),
        sa.Column("config_snapshot", json_type, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requirement_id"], ["project_requirements.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cost_estimates_organization_id", "cost_estimates", ["organization_id"])
    op.create_index("ix_cost_estimates_project_id", "cost_estimates", ["project_id"])
    op.create_index(
        "ix_cost_estimates_org_proj", "cost_estimates", ["organization_id", "project_id"]
    )

    op.create_table(
        "cost_components",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("estimate_id", sa.Uuid(), nullable=False),
        sa.Column("scenario", sa.String(length=30), nullable=False),
        sa.Column("component_group", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("quantity", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("unit", sa.String(length=40), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("total_cost", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("source_label", sa.String(length=120), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["estimate_id"], ["cost_estimates.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cost_components_estimate_id", "cost_components", ["estimate_id"])
    op.create_index("ix_cost_components_scenario", "cost_components", ["scenario"])


def downgrade() -> None:
    op.drop_index("ix_cost_components_scenario", table_name="cost_components")
    op.drop_index("ix_cost_components_estimate_id", table_name="cost_components")
    op.drop_table("cost_components")

    op.drop_index("ix_cost_estimates_org_proj", table_name="cost_estimates")
    op.drop_index("ix_cost_estimates_project_id", table_name="cost_estimates")
    op.drop_index("ix_cost_estimates_organization_id", table_name="cost_estimates")
    op.drop_table("cost_estimates")

    op.drop_index("ix_tasks_project_id", table_name="tasks")
    op.drop_index("ix_tasks_module_id", table_name="tasks")
    op.drop_table("tasks")

    op.drop_index("ix_project_modules_requirement_id", table_name="project_modules")
    op.drop_index("ix_project_modules_project_id", table_name="project_modules")
    op.drop_table("project_modules")

    op.drop_index("ix_project_requirements_project_id", table_name="project_requirements")
    op.drop_index("ix_project_requirements_organization_id", table_name="project_requirements")
    op.drop_table("project_requirements")

    op.drop_index("ix_estimation_config_config_key", table_name="estimation_config")
    op.drop_table("estimation_config")

    op.drop_index("ix_regional_rates_lookup", table_name="regional_rates")
    op.drop_index("ix_regional_rates_source_id", table_name="regional_rates")
    op.drop_index("ix_regional_rates_role_id", table_name="regional_rates")
    op.drop_table("regional_rates")

    op.drop_index("ix_developer_roles_code", table_name="developer_roles")
    op.drop_table("developer_roles")

    op.drop_table("pricing_sources")
    if op.get_bind().dialect.name == "postgresql":
        sa.Enum(name="rate_type").drop(op.get_bind(), checkfirst=True)
