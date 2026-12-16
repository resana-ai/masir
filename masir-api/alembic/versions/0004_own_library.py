"""the person's own books and courses, own tasks in a week, and unknown prices

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-23
"""

import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # until now no price meant free; from here on it means nobody could read the price
    op.execute(
        sa.text("UPDATE api.learning_resources SET price_usd = 0 WHERE price_toman IS NULL AND price_usd IS NULL")
    )
    op.create_table(
        "library_items",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.String(80), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("author", sa.String(200)),
        sa.Column("url", sa.String(1000)),
        sa.Column("format", sa.String(20), nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("progress BETWEEN 0 AND 100", name="ck_library_item_progress"),
        sa.CheckConstraint("format IN ('video', 'text', 'interactive', 'book')", name="ck_library_item_format"),
        schema="api",
    )
    op.create_index(op.f("ix_api_library_items_user_id"), "library_items", ["user_id"], schema="api")
    op.add_column(
        "weekly_tasks", sa.Column("is_own", sa.Boolean(), nullable=False, server_default="false"), schema="api"
    )
    op.add_column("weekly_tasks", sa.Column("library_item_id", sa.Uuid()), schema="api")
    op.create_foreign_key(
        "fk_weekly_tasks_library_item",
        "weekly_tasks",
        "library_items",
        ["library_item_id"],
        ["id"],
        source_schema="api",
        referent_schema="api",
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_weekly_tasks_library_item", "weekly_tasks", schema="api")
    op.drop_column("weekly_tasks", "library_item_id", schema="api")
    op.drop_column("weekly_tasks", "is_own", schema="api")
    op.drop_table("library_items", schema="api")
