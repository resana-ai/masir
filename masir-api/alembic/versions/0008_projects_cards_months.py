"""Project steps and self-check, review cards, and the page of a month

Revision ID: 0008
Revises: 0007
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

TIME = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.add_column(
        "practice_projects", sa.Column("self_check", JSONB(), nullable=False, server_default="{}"), schema="api"
    )
    op.add_column("practice_projects", sa.Column("result_url", sa.String(1000)), schema="api")
    op.create_table(
        "review_cards",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.String(80), nullable=False),
        sa.Column("item_id", sa.Uuid(), sa.ForeignKey("api.library_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question", sa.String(300), nullable=False),
        sa.Column("answer", sa.String(600), nullable=False),
        sa.Column("quote", sa.String(600)),
        sa.Column("made_by", sa.String(10), nullable=False),
        sa.Column("box", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("due_on", sa.Date(), nullable=False),
        sa.Column("reviewed_at", TIME),
        sa.Column("created_at", TIME, nullable=False),
        sa.CheckConstraint("made_by IN ('person', 'ai')", name="ck_review_card_made_by"),
        sa.CheckConstraint("made_by = 'person' OR quote IS NOT NULL", name="ck_review_card_quote"),
        schema="api",
    )
    op.create_index("ix_api_review_cards_due", "review_cards", ["user_id", "due_on"], schema="api")
    op.create_index("ix_api_review_cards_item_id", "review_cards", ["item_id"], schema="api")
    op.create_table(
        "shared_months",
        sa.Column("user_id", sa.String(80), primary_key=True),
        sa.Column("year", sa.Integer(), primary_key=True),
        sa.Column("month", sa.Integer(), primary_key=True),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("page", JSONB(), nullable=False),
        sa.Column("shared_at", TIME, nullable=False),
        schema="api",
    )


def downgrade() -> None:
    op.drop_table("shared_months", schema="api")
    op.drop_table("review_cards", schema="api")
    op.drop_column("practice_projects", "result_url", schema="api")
    op.drop_column("practice_projects", "self_check", schema="api")
