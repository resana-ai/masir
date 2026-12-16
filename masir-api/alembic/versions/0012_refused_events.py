"""What was refused for good is set aside where it can be seen, and a data request stays open until it is done

Revision ID: 0012
Revises: 0011
"""

import sqlalchemy as sa

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("outbox", sa.Column("set_aside_at", sa.DateTime(timezone=True)), schema="api")
    op.add_column("processed_events", sa.Column("open_event", sa.JSON()), schema="api")
    op.add_column("processed_events", sa.Column("last_error", sa.Text()), schema="api")


def downgrade() -> None:
    op.drop_column("processed_events", "last_error", schema="api")
    op.drop_column("processed_events", "open_event", schema="api")
    op.drop_column("outbox", "set_aside_at", schema="api")
