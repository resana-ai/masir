"""Progress and cancelling of roadmap jobs, and request counts that every replica shares

Revision ID: 0010
Revises: 0009
"""

import sqlalchemy as sa

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

STATUS = "ck_roadmap_job_status"


def _status(names: str) -> None:
    op.drop_constraint(STATUS, "roadmap_jobs", schema="api", type_="check")
    op.create_check_constraint(STATUS, "roadmap_jobs", f"status IN ({names})", schema="api")


def upgrade() -> None:
    op.add_column("roadmap_jobs", sa.Column("progress", sa.Integer(), nullable=False, server_default="0"), schema="api")
    op.add_column("roadmap_jobs", sa.Column("ai_answered", sa.Boolean()), schema="api")
    _status("'queued', 'running', 'completed', 'failed', 'cancelled'")
    op.create_table(
        "request_counts",
        sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("minute", sa.Integer(), primary_key=True),
        sa.Column("count", sa.Integer(), nullable=False),
        schema="api",
    )
    op.create_index("ix_api_request_counts_minute", "request_counts", ["minute"], schema="api")


def downgrade() -> None:
    op.drop_table("request_counts", schema="api")
    op.execute("UPDATE api.roadmap_jobs SET status = 'failed' WHERE status = 'cancelled'")
    _status("'queued', 'running', 'completed', 'failed'")
    op.drop_column("roadmap_jobs", "ai_answered", schema="api")
    op.drop_column("roadmap_jobs", "progress", schema="api")
