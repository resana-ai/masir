"""changes suggested for a plan

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-23
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "plan_changes",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.String(80), nullable=False),
        sa.Column("goal_id", sa.Uuid(), sa.ForeignKey("api.goals.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("week_year", sa.Integer(), nullable=False),
        sa.Column("week_number", sa.Integer(), nullable=False),
        sa.Column("before", sa.Float(), nullable=False),
        sa.Column("after", sa.Float(), nullable=False),
        sa.Column("details", JSONB(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="proposed"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("decided_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("goal_id", "kind", "week_year", "week_number", name="uq_plan_change"),
        sa.CheckConstraint("kind IN ('missed', 'holiday', 'calendar')", name="ck_plan_change_kind"),
        sa.CheckConstraint("status IN ('proposed', 'accepted', 'declined')", name="ck_plan_change_status"),
        schema="api",
    )
    for column in ("user_id", "goal_id"):
        op.create_index(op.f(f"ix_api_plan_changes_{column}"), "plan_changes", [column], schema="api")


def downgrade() -> None:
    op.drop_table("plan_changes", schema="api")
