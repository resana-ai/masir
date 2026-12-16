"""
SQLAlchemy models for roadmap planning and milestone management.

Models:
- Roadmap: Generated learning roadmap for a specific goal
- Milestone: Individual learning milestone within a roadmap
- PracticeProject: Hands-on project associated with milestones
- ProjectEvidence: User-submitted evidence for project completion
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from masir_api.database import ApiBase


class Roadmap(ApiBase):
    """Generated learning roadmap for achieving a career goal."""

    __tablename__ = "roadmaps"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    goal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("goals.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    # Roadmap metadata
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Generation mode and status
    generation_mode: Mapped[str] = mapped_column(
        String(20), nullable=False, default="full"
    )  # "full", "simple"
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="draft"
    )  # "draft", "active", "completed", "abandoned"

    # Time estimates (Constitution Principle I: Always ranges, never single points)
    estimated_weeks_min: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    estimated_weeks_max: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    # Version and revision tracking
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    parent_roadmap_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roadmaps.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Generation metadata
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    generated_by: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # "ai-planner", "simple-fallback", "user-edited"

    # Completion tracking
    completion_percentage: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Audit fields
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

    # Relationships
    milestones: Mapped[list["Milestone"]] = relationship(
        "Milestone",
        back_populates="roadmap",
        cascade="all, delete-orphan",
        order_by="Milestone.sequence_order",
        lazy="selectin",
    )

    parent_roadmap: Mapped["Roadmap | None"] = relationship(
        "Roadmap",
        remote_side=[id],
        lazy="select",
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "estimated_weeks_min >= 1",
            name="ck_roadmap_min_weeks_positive"
        ),
        CheckConstraint(
            "estimated_weeks_max <= 104",
            name="ck_roadmap_max_weeks_ceiling"
        ),
        CheckConstraint(
            "estimated_weeks_max >= estimated_weeks_min",
            name="ck_roadmap_weeks_range_valid"
        ),
        CheckConstraint(
            "completion_percentage >= 0.0 AND completion_percentage <= 100.0",
            name="ck_roadmap_completion_percentage"
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_roadmap_version_positive"
        ),
        UniqueConstraint("user_id", "goal_id", "version", name="uq_roadmap_user_goal_version"),
    )


class Milestone(ApiBase):
    """Individual learning milestone within a roadmap."""

    __tablename__ = "milestones"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roadmaps.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    # Milestone content
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    # "I can..." outcome statements
    outcome_statement_fa: Mapped[str] = mapped_column(Text, nullable=False)
    outcome_statement_en: Mapped[str] = mapped_column(Text, nullable=False)

    # Ordering and prerequisites
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    prerequisite_milestone_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )

    # Skills covered by this milestone
    skill_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    target_skill_level: Mapped[int] = mapped_column(
        Integer, nullable=False, default=2
    )  # 1-4 scale

    # Time estimates
    estimated_hours_min: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_hours_max: Mapped[int] = mapped_column(Integer, nullable=False)

    # Resources (references to catalog, never fabricated)
    learning_resources: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )  # [{"resource_id": "uuid", "resource_type": "course", "priority": 1}]

    # Completion tracking
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_started"
    )  # "not_started", "in_progress", "completed", "skipped"

    completion_percentage: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Audit fields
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

    # Relationships
    roadmap: Mapped["Roadmap"] = relationship(
        "Roadmap", back_populates="milestones"
    )

    practice_projects: Mapped[list["PracticeProject"]] = relationship(
        "PracticeProject",
        back_populates="milestone",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "sequence_order >= 0",
            name="ck_milestone_sequence_order_non_negative"
        ),
        CheckConstraint(
            "target_skill_level >= 1 AND target_skill_level <= 4",
            name="ck_milestone_skill_level_range"
        ),
        CheckConstraint(
            "estimated_hours_min >= 1",
            name="ck_milestone_min_hours_positive"
        ),
        CheckConstraint(
            "estimated_hours_max >= estimated_hours_min",
            name="ck_milestone_hours_range_valid"
        ),
        CheckConstraint(
            "completion_percentage >= 0.0 AND completion_percentage <= 100.0",
            name="ck_milestone_completion_percentage"
        ),
        UniqueConstraint(
            "roadmap_id", "sequence_order",
            name="uq_milestone_roadmap_sequence"
        ),
    )


class PracticeProject(ApiBase):
    """Hands-on practice project associated with a milestone."""

    __tablename__ = "practice_projects"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    milestone_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("milestones.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    # Project content
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    brief: Mapped[str] = mapped_column(Text, nullable=False)
    detailed_requirements: Mapped[str] = mapped_column(Text, nullable=False)

    # Project specifications
    difficulty_level: Mapped[int] = mapped_column(
        Integer, nullable=False, default=2
    )  # 1-4 scale
    estimated_hours: Mapped[int] = mapped_column(Integer, nullable=False)

    # Skills reinforced by this project
    reinforced_skill_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )

    # Project deliverables checklist
    deliverables: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )  # [{"item": "Create user authentication", "completed": false}]

    # Example resources and inspiration
    example_projects: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )  # [{"title": "Example Todo App", "url": "https://...", "description": "..."}]

    # Completion tracking
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_started"
    )  # "not_started", "in_progress", "completed", "submitted"
    # the person's own view of their work: criterion -> 0 not yet, 1 partly, 2 yes
    self_check: Mapped[dict[str, int]] = mapped_column(JSONB, nullable=False, default=dict, server_default="{}")
    result_url: Mapped[str | None] = mapped_column(String(1000))

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Audit fields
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

    # Relationships
    milestone: Mapped["Milestone"] = relationship(
        "Milestone", back_populates="practice_projects"
    )

    evidence_submissions: Mapped[list["ProjectEvidence"]] = relationship(
        "ProjectEvidence",
        back_populates="practice_project",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "difficulty_level >= 1 AND difficulty_level <= 4",
            name="ck_practice_project_difficulty_range"
        ),
        CheckConstraint(
            "estimated_hours >= 1",
            name="ck_practice_project_hours_positive"
        ),
    )


class ProjectEvidence(ApiBase):
    """User-submitted evidence for practice project completion."""

    __tablename__ = "project_evidence"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    practice_project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("practice_projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)

    # Evidence content
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    # Evidence links and artifacts
    portfolio_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    repository_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    demo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Evidence metadata
    evidence_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # "repository", "portfolio", "demo", "documentation", "other"

    # Self-assessment
    completion_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    challenges_faced: Mapped[str | None] = mapped_column(Text, nullable=True)
    lessons_learned: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Deliverables completion
    completed_deliverables: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )  # List of completed deliverable IDs

    # Audit fields
    submitted_at: Mapped[datetime] = mapped_column(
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

    # Relationships
    practice_project: Mapped["PracticeProject"] = relationship(
        "PracticeProject", back_populates="evidence_submissions"
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint(
            "practice_project_id", "user_id",
            name="uq_project_evidence_user_project"
        ),
    )
