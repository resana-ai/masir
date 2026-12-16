"""the starter catalogue said "limited" for resources nobody had tried from Iran

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-23
"""

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        sa.text(
            "UPDATE api.learning_resources SET access_label = 'unchecked'"
            " WHERE access_label = 'limited' AND last_checked IS NULL AND quality_score IS NULL"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("UPDATE api.learning_resources SET access_label = 'limited' WHERE access_label = 'unchecked'"))
