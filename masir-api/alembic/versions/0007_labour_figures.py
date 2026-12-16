"""Official labour market rates by quarter

Revision ID: 0007
Revises: 0006
"""

import sqlalchemy as sa

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "labour_figures",
        sa.Column("indicator", sa.String(20), primary_key=True),
        sa.Column("period", sa.String(6), primary_key=True),
        sa.Column("percent", sa.Float(), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=False),
        schema="api",
    )


def downgrade() -> None:
    op.drop_table("labour_figures", schema="api")
