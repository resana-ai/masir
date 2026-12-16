"""connections to Sohbat and Jaryan

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-23
"""

import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("ck_connection_kind", "connections", schema="api")
    op.create_check_constraint(
        "ck_connection_kind", "connections", "kind IN ('tavan', 'tajrobe', 'sohbat', 'jaryan')", schema="api"
    )


def downgrade() -> None:
    op.execute(sa.text("DELETE FROM api.connections WHERE kind IN ('sohbat', 'jaryan')"))
    op.drop_constraint("ck_connection_kind", "connections", schema="api")
    op.create_check_constraint("ck_connection_kind", "connections", "kind IN ('tavan', 'tajrobe')", schema="api")
