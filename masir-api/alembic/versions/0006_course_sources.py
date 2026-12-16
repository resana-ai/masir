"""courses and exercises read from other sites

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-23
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op
from masir_api.services.normalizer import squeezed

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

TIME = sa.DateTime(timezone=True)
NEW_COLUMNS = {
    "resource_providers": [sa.Column("name_en", sa.String(100))],
    "learning_resources": [
        sa.Column("duration_minutes", sa.Integer()),
        sa.Column("source", sa.String(40)),
        sa.Column("external_id", sa.String(200)),
        sa.Column("teacher", sa.String(200)),
        sa.Column("source_rating", sa.Float()),
        sa.Column("source_ratings_count", sa.Integer()),
        sa.Column("search_text", sa.Text(), nullable=False, server_default=""),
    ],
    "library_items": [
        sa.Column("resource_id", sa.Uuid(), sa.ForeignKey("api.learning_resources.id", ondelete="SET NULL")),
        sa.Column("certificate_url", sa.String(1000)),
        sa.Column("finished_at", TIME),
    ],
}


def upgrade() -> None:
    for table, columns in NEW_COLUMNS.items():
        for column in columns:
            op.add_column(table, column, schema="api")
    op.alter_column("learning_resources", "level", nullable=True, schema="api")
    op.create_unique_constraint("uq_resource_source", "learning_resources", ["source", "external_id"], schema="api")
    op.create_unique_constraint("uq_library_item_resource", "library_items", ["user_id", "resource_id"], schema="api")
    op.create_index("ix_api_library_items_resource_id", "library_items", ["resource_id"], schema="api")
    op.create_table(
        "course_sources",
        sa.Column("key", sa.String(40), primary_key=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("status", sa.String(20), nullable=False, server_default="never"),
        sa.Column("error", sa.String(300)),
        sa.Column("failures", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("found", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("etag", sa.String(300)),
        sa.Column("modified", sa.String(100)),
        *(sa.Column(name, TIME) for name in ("last_try", "last_success", "last_whole", "next_at", "lease_until")),
        schema="api",
    )
    op.create_table(
        "exercises",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("source", sa.String(40), nullable=False),
        sa.Column("external_id", sa.String(200), nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("level", sa.String(20)),
        sa.Column("topics", JSONB(), nullable=False),
        sa.Column("solved", sa.Integer()),
        sa.Column("tried", sa.Integer()),
        sa.Column("read_at", TIME, nullable=False),
        sa.Column("search_text", sa.Text(), nullable=False, server_default=""),
        sa.UniqueConstraint("source", "external_id", name="uq_exercise_source"),
        schema="api",
    )
    op.create_index("ix_api_exercises_level", "exercises", ["level"], schema="api")
    op.create_table(
        "exercise_skills",
        sa.Column("exercise_id", sa.Uuid(), sa.ForeignKey("api.exercises.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("skill_id", sa.Uuid(), sa.ForeignKey("api.skills.id", ondelete="CASCADE"), primary_key=True),
        schema="api",
    )
    op.create_index("ix_api_exercise_skills_skill_id", "exercise_skills", ["skill_id"], schema="api")
    op.create_table(
        "milestone_exercises",
        sa.Column("milestone_id", sa.Uuid(), sa.ForeignKey("api.milestones.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("exercise_id", sa.Uuid(), sa.ForeignKey("api.exercises.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("user_id", sa.String(80), nullable=False),
        sa.Column("added_at", TIME, nullable=False),
        sa.Column("done_at", TIME),
        schema="api",
    )
    op.create_index("ix_api_milestone_exercises_user_id", "milestone_exercises", ["user_id"], schema="api")
    link = op.get_bind()
    for id_, title in link.execute(sa.text("SELECT id, title FROM api.learning_resources")).all():
        link.execute(
            sa.text("UPDATE api.learning_resources SET search_text = :words WHERE id = :id"),
            {"words": squeezed(title), "id": id_},
        )


def downgrade() -> None:
    for table in ("milestone_exercises", "exercise_skills", "exercises", "course_sources"):
        op.drop_table(table, schema="api")
    op.execute("UPDATE api.learning_resources SET level = 'beginner' WHERE level IS NULL")
    op.alter_column("learning_resources", "level", nullable=False, schema="api")
    op.drop_constraint("uq_library_item_resource", "library_items", schema="api")
    op.drop_constraint("uq_resource_source", "learning_resources", schema="api")
    for table, columns in NEW_COLUMNS.items():
        for column in reversed(columns):
            op.drop_column(table, column.name, schema="api")
