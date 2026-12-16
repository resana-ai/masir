"""Tables that connect Masir to the rest of Resana, and the records its workers keep."""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from masir_api.database import ApiBase


def _now() -> datetime:
    return datetime.now(UTC)


def _id() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)


class RoadmapJob(ApiBase):
    """A roadmap being generated. The row is the queue: a worker claims it with SKIP LOCKED."""

    __tablename__ = "roadmap_jobs"

    id: Mapped[uuid.UUID] = _id()
    user_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    goal_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("goals.id", ondelete="CASCADE"), index=True)
    roadmap_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("roadmaps.id", ondelete="SET NULL"))
    mode: Mapped[str] = mapped_column(String(20), default="full")
    options: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    org_id: Mapped[str | None] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    error_code: Mapped[str | None] = mapped_column(String(60))
    progress: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    ai_answered: Mapped[bool | None] = mapped_column(Boolean)  # None: no wording by AI was asked for
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    __table_args__ = (
        CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed', 'cancelled')", name="ck_roadmap_job_status"
        ),
    )


class PlanChange(ApiBase):
    """One change Masir suggests for a plan. Only the person's yes makes it count."""

    __tablename__ = "plan_changes"

    id: Mapped[uuid.UUID] = _id()
    user_id: Mapped[str] = mapped_column(String(80), index=True)
    goal_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("goals.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    week_year: Mapped[int] = mapped_column(Integer)
    week_number: Mapped[int] = mapped_column(Integer)
    # hours of that week; for "missed" the hours that were not done and the weeks to add to the estimate
    before: Mapped[float] = mapped_column(Float)
    after: Mapped[float] = mapped_column(Float)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="proposed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint("goal_id", "kind", "week_year", "week_number", name="uq_plan_change"),
        CheckConstraint("kind IN ('missed', 'holiday', 'calendar')", name="ck_plan_change_kind"),
        CheckConstraint("status IN ('proposed', 'accepted', 'declined')", name="ck_plan_change_status"),
    )


class ReadinessSnapshot(ApiBase):
    """Readiness as it was measured. History is read from here and never reconstructed."""

    __tablename__ = "readiness_snapshots"

    id: Mapped[uuid.UUID] = _id()
    user_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    goal_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("goals.id", ondelete="CASCADE"))
    readiness_percentage: Mapped[float] = mapped_column(Float)
    milestones_completed: Mapped[int] = mapped_column(Integer, default=0)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    __table_args__ = (Index("ix_readiness_goal_time", "goal_id", "recorded_at"),)


class SkillEvidence(ApiBase):
    """Proof of a skill besides the person's own rating. It disappears when its source is revoked."""

    __tablename__ = "skill_evidence"

    id: Mapped[uuid.UUID] = _id()
    user_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    source: Mapped[str] = mapped_column(String(20))  # milestone, or what an event of another product brought
    ref_id: Mapped[str] = mapped_column(String(120))
    # empty for a badge or session that names no Masir skill: a witness, never a level
    skill_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"))
    level: Mapped[int | None] = mapped_column(Integer)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    __table_args__ = (
        CheckConstraint("level IS NULL OR level BETWEEN 1 AND 4", name="ck_skill_evidence_level"),
        UniqueConstraint(
            "user_id", "source", "ref_id", "skill_id", name="uq_skill_evidence", postgresql_nulls_not_distinct=True
        ),
    )


class Connection(ApiBase):
    """Another Resana product this person allowed Masir to use as a source. Off unless turned on."""

    __tablename__ = "connections"

    user_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    kind: Mapped[str] = mapped_column(String(20), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    __table_args__ = (CheckConstraint("kind IN ('tavan', 'tajrobe', 'sohbat', 'jaryan')", name="ck_connection_kind"),)


class CalendarFeed(ApiBase):
    """The iCal feed link. Only its hash is kept, so the link is shown once and can be revoked."""

    __tablename__ = "calendar_feeds"

    user_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Cohort(ApiBase):
    """A group an organisation runs. Only its admins in Core may manage or read it."""

    __tablename__ = "cohorts"

    id: Mapped[uuid.UUID] = _id()
    org_id: Mapped[str] = mapped_column(String(80), index=True)
    name: Mapped[str] = mapped_column(String(200))
    role_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("roles.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(20), default="active")
    join_code_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    capacity: Mapped[int] = mapped_column(Integer)
    created_by: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    __table_args__ = (CheckConstraint("status IN ('active', 'closed')", name="ck_cohort_status"),)


class CohortMember(ApiBase):
    """``individual`` sharing is the member's own choice, withdrawn at any time."""

    __tablename__ = "cohort_members"

    id: Mapped[uuid.UUID] = _id()
    cohort_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cohorts.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(String(80), index=True)
    share_level: Mapped[str] = mapped_column(String(20), default="aggregate_only")
    consented_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    grant_id: Mapped[str | None] = mapped_column(String(80), index=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    __table_args__ = (
        CheckConstraint("share_level IN ('aggregate_only', 'individual')", name="ck_cohort_share_level"),
        UniqueConstraint("cohort_id", "user_id", name="uq_cohort_member"),
    )


class OpsLog(ApiBase):
    """What Resana staff did here."""

    __tablename__ = "ops_log"

    id: Mapped[uuid.UUID] = _id()
    actor: Mapped[str] = mapped_column(String(80))
    action: Mapped[str] = mapped_column(String(60), index=True)
    target: Mapped[str] = mapped_column(String(120), default="")
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)


class OutboxEvent(ApiBase):
    """Written in the same transaction as the change; the relay sends it to Kafka."""

    __tablename__ = "outbox"

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    topic: Mapped[str] = mapped_column(String(120))
    key: Mapped[str] = mapped_column(String(120))
    user_id: Mapped[str | None] = mapped_column(String(80), index=True)
    event: Mapped[dict[str, Any]] = mapped_column(JSONB)
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    set_aside_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # refused for good, see last_error


class ProcessedEvent(ApiBase):
    """Events already handled, so a redelivery does nothing. ``last_error`` stays on one that was passed over.

    ``open_event`` holds a data request that could not be done yet; the consumer tries it again until it is.
    """

    __tablename__ = "processed_events"

    event_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    type: Mapped[str] = mapped_column(String(120))
    open_event: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True))
    last_error: Mapped[str | None] = mapped_column(Text)
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)


class RequestCount(ApiBase):
    """How often somebody did something in one minute. ``key`` is a hash; rows live for an hour."""

    __tablename__ = "request_counts"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    minute: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False, index=True)
    count: Mapped[int] = mapped_column(Integer)


class ToolCall(ApiBase):
    """An assistant's call that waits for a model. ``key`` is a hash of the tool and its input. Without a ``status``
    the work still runs. Rows live for a day."""

    __tablename__ = "tool_calls"

    user_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    status: Mapped[int | None] = mapped_column(Integer)
    answer: Mapped[Any | None] = mapped_column(JSON)  # not JSONB: it is told again with its fields in the same order
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    told_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
