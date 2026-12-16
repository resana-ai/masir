"""Study groups with a shared plan

Revision ID: 0009
Revises: 0008
"""

import sqlalchemy as sa

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

TIME = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "study_groups",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("join_code_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("created_at", TIME, nullable=False),
        schema="api",
    )
    op.create_table(
        "study_group_members",
        sa.Column("group_id", sa.Uuid(), sa.ForeignKey("api.study_groups.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("user_id", sa.String(80), primary_key=True),
        sa.Column("joined_at", TIME, nullable=False),
        schema="api",
    )
    op.create_index("ix_api_study_group_members_user_id", "study_group_members", ["user_id"], schema="api")
    op.create_table(
        "study_group_topics",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("group_id", sa.Uuid(), sa.ForeignKey("api.study_groups.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("due_on", sa.Date(), nullable=False),
        sa.Column("url", sa.String(1000)),
        sa.Column("created_at", TIME, nullable=False),
        schema="api",
    )
    op.create_index("ix_api_study_group_topics_group_id", "study_group_topics", ["group_id"], schema="api")


def downgrade() -> None:
    for table in ("study_group_topics", "study_group_members", "study_groups"):
        op.drop_table(table, schema="api")
