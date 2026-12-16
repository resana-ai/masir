"""A part of a word is found through an index, however many courses and exercises there are

Revision ID: 0013
Revises: 0012
"""

from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA public")
    for table in ("learning_resources", "exercises"):
        op.create_index(
            f"ix_{table}_search_text",
            table,
            ["search_text"],
            schema="api",
            postgresql_using="gin",
            postgresql_ops={"search_text": "public.gin_trgm_ops"},
        )


def downgrade() -> None:
    for table in ("learning_resources", "exercises"):
        op.drop_index(f"ix_{table}_search_text", table_name=table, schema="api")
