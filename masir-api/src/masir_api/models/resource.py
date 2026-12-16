"""
Learning resource catalog models for Masir.

Implements ResourceProvider, LearningResource, ResourceSkillTag,
and UserResourceAction with strict commercial neutrality and accessibility metadata.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    event,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from masir_api.database import ApiBase
from masir_api.services.normalizer import squeezed


class ResourceProvider(ApiBase):
    """Platform or publisher providing learning resources."""

    __tablename__ = "resource_providers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(100))
    website_url: Mapped[str] = mapped_column(String(500), nullable=False)
    affiliate_program: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    resources: Mapped[list["LearningResource"]] = relationship(
        "LearningResource", back_populates="provider", cascade="all, delete-orphan"
    )


class LearningResource(ApiBase):
    """
    Curated learning resource with Iran accessibility metadata and neutrality attributes.
    Zero fabricated resources allowed in roadmaps.
    """

    __tablename__ = "learning_resources"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    provider_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resource_providers.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(300), index=True, nullable=False)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="fa", index=True, nullable=False)  # "fa", "en", "mixed"
    format: Mapped[str] = mapped_column(String(20), default="video", index=True, nullable=False)  # "video", "text", "interactive", "book"
    duration_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_minutes: Mapped[int | None] = mapped_column(Integer)  # as the source says it; hours are for planning
    price_toman: Mapped[int | None] = mapped_column(Integer, nullable=True)
    price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    # "beginner", "intermediate", "advanced", or nothing where the page does not say it
    level: Mapped[str | None] = mapped_column(String(20), index=True)
    access_label: Mapped[str] = mapped_column(
        String(20), default="direct", index=True, nullable=False
    )  # "direct", "limited", "fx_payment", or "unchecked" until somebody tried it from Iran
    is_affiliate: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)
    quality_score: Mapped[float | None] = mapped_column(Float, index=True, nullable=True)
    broken_reports_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="active", index=True, nullable=False
    )  # "active", "broken", "blocked"
    last_checked: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # read by one of ``masir_api.sources``; empty for a row an editor wrote
    source: Mapped[str | None] = mapped_column(String(40))
    external_id: Mapped[str | None] = mapped_column(String(200))
    teacher: Mapped[str | None] = mapped_column(String(200))
    source_rating: Mapped[float | None] = mapped_column(Float)
    source_ratings_count: Mapped[int | None] = mapped_column(Integer)
    search_text: Mapped[str] = mapped_column(Text, default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    provider: Mapped["ResourceProvider"] = relationship(
        "ResourceProvider", back_populates="resources"
    )
    skill_tags: Mapped[list["ResourceSkillTag"]] = relationship(
        "ResourceSkillTag", back_populates="resource", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_resource_status_access", "status", "access_label"),
        Index("idx_resource_lang_format", "language", "format"),
        UniqueConstraint("source", "external_id", name="uq_resource_source"),
        Index(
            "ix_learning_resources_search_text",
            "search_text",
            postgresql_using="gin",
            postgresql_ops={"search_text": "public.gin_trgm_ops"},
        ),
    )


class ResourceSkillTag(ApiBase):
    """Association of a learning resource with a taxonomy skill."""

    __tablename__ = "resource_skill_tags"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resource_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("learning_resources.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    relevance_score: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)

    resource: Mapped["LearningResource"] = relationship(
        "LearningResource", back_populates="skill_tags"
    )

    __table_args__ = (
        Index("idx_resource_skill_unique", "resource_id", "skill_id", unique=True),
    )


class UserResourceAction(ApiBase):
    """User actions: saves, 1-5 ratings, and broken link reports."""

    __tablename__ = "user_resource_actions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    resource_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("learning_resources.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    is_saved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1 to 5
    reported_broken: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    broken_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    __table_args__ = (
        Index("idx_user_resource_unique", "user_id", "resource_id", unique=True),
    )


class CourseSource(ApiBase):
    """A site Masir may read. Off until a member of staff switches it on."""

    __tablename__ = "course_sources"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(20), default="never")  # never, ok, partial, failed, stopped
    error: Mapped[str | None] = mapped_column(String(300))
    failures: Mapped[int] = mapped_column(Integer, default=0)
    found: Mapped[int] = mapped_column(Integer, default=0)
    etag: Mapped[str | None] = mapped_column(String(300))
    modified: Mapped[str | None] = mapped_column(String(100))
    last_try: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_success: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_whole: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # the list was read to its end
    next_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Exercise(ApiBase):
    """A practice exercise of another site: its name, level and address, never its text."""

    __tablename__ = "exercises"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    source: Mapped[str] = mapped_column(String(40))
    external_id: Mapped[str] = mapped_column(String(200))
    title: Mapped[str] = mapped_column(String(300))
    url: Mapped[str] = mapped_column(String(1000))
    level: Mapped[str | None] = mapped_column(String(20), index=True)  # easy, medium, hard
    topics: Mapped[list[str]] = mapped_column(JSONB, default=list)
    solved: Mapped[int | None] = mapped_column(Integer)
    tried: Mapped[int | None] = mapped_column(Integer)
    read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    search_text: Mapped[str] = mapped_column(Text, default="", server_default="")

    skill_tags: Mapped[list["ExerciseSkill"]] = relationship(cascade="all, delete-orphan", lazy="selectin")

    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_exercise_source"),
        Index(
            "ix_exercises_search_text",
            "search_text",
            postgresql_using="gin",
            postgresql_ops={"search_text": "public.gin_trgm_ops"},
        ),
    )


class ExerciseSkill(ApiBase):
    __tablename__ = "exercise_skills"

    exercise_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("exercises.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class MilestoneExercise(ApiBase):
    """An exercise a person chose as practice for a milestone. Doing it is their own statement."""

    __tablename__ = "milestone_exercises"

    milestone_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("milestones.id", ondelete="CASCADE"), primary_key=True)
    exercise_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("exercises.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(80), index=True)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    exercise: Mapped["Exercise"] = relationship(lazy="selectin")


@event.listens_for(LearningResource, "before_insert")
@event.listens_for(LearningResource, "before_update")
def _spell(_: object, __: object, row: LearningResource) -> None:
    row.search_text = squeezed(f"{row.title} {row.teacher or ''}")


@event.listens_for(Exercise, "before_insert")
@event.listens_for(Exercise, "before_update")
def _spell_exercise(_: object, __: object, row: Exercise) -> None:
    row.search_text = squeezed(row.title)
