"""Why a goal matters, by when, and how the person likes to learn; a day for a task; course searches that are kept

Revision ID: 0014
Revises: 0013
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("goals", sa.Column("reason", sa.String(300)), schema="api")
    op.add_column("goals", sa.Column("ready_by", sa.Date()), schema="api")
    op.add_column("goals", sa.Column("learning", postgresql.JSONB(), nullable=False, server_default="{}"), schema="api")
    op.add_column("weekly_tasks", sa.Column("day", sa.Integer()), schema="api")
    op.add_column(
        "weekly_tasks", sa.Column("important", sa.Boolean(), nullable=False, server_default="false"), schema="api"
    )
    op.add_column("weekly_tasks", sa.Column("url", sa.String(1000)), schema="api")
    op.create_check_constraint("ck_weekly_task_day", "weekly_tasks", "day BETWEEN 0 AND 6", schema="api")
    op.create_table(
        "course_searches",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.String(80), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("query", sa.String(600), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "name", name="uq_course_search_name"),
        schema="api",
    )
    op.create_index("ix_course_searches_user_id", "course_searches", ["user_id"], schema="api")


def downgrade() -> None:
    op.drop_table("course_searches", schema="api")
    op.drop_constraint("ck_weekly_task_day", "weekly_tasks", schema="api")
    for table, names in (("weekly_tasks", ("url", "important", "day")), ("goals", ("learning", "ready_by", "reason"))):
        for name in names:
            op.drop_column(table, name, schema="api")
