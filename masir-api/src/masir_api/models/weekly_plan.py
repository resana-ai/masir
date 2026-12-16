"""
SQLAlchemy models for Jalali weekly planning, task tracking, and busy periods.

Models:
- WeeklyPlan: Plan for a specific Jalali week (Saturday-start) with capacity and reflections
- WeeklyTask: Individual learning/practice task within a weekly plan (3-6 tasks per week)
- BusyPeriod: User-defined or auto-suggested low-capacity period (Nowruz, exams, travel)
"""

import uuid
from datetime import UTC, date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from masir_api.database import ApiBase


class WeeklyPlan(ApiBase):
    """
    Weekly execution plan anchored to a Jalali week (starting Saturday).

    Follows Constitution Principle I (honest pacing, blameless adjustments)
    and spec rules (Saturday-Friday week structure).
    """

    __tablename__ = "weekly_plans"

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

    # Jalali calendar fields
    week_year: Mapped[int] = mapped_column(Integer, nullable=False)  # e.g. 1405
    week_number: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-53

    # Date bounds in Gregorian for DB indexing & scheduling
    start_date: Mapped[date] = mapped_column(Date, nullable=False)  # Saturday
    end_date: Mapped[date] = mapped_column(Date, nullable=False)  # Friday

    # Status: pending, active, completed, busy
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", index=True
    )

    # Capacity percentage: 0, 25, 50, 100
    capacity_percentage: Mapped[int] = mapped_column(
        Integer, nullable=False, default=100
    )

    # Weekly reflection (end-of-week blameless check-in)
    reflection_difficulty: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )  # "easy", "normal", "hard"
    reflection_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    reflected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Target & completed hours
    target_hours: Mapped[float] = mapped_column(Float, nullable=False, default=10.0)
    completed_hours: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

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
    tasks: Mapped[list["WeeklyTask"]] = relationship(
        "WeeklyTask",
        back_populates="weekly_plan",
        cascade="all, delete-orphan",
        order_by="WeeklyTask.order_index",
        lazy="selectin",
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "week_number >= 1 AND week_number <= 53",
            name="ck_weekly_plan_week_number_range",
        ),
        CheckConstraint(
            "capacity_percentage IN (0, 25, 50, 100)",
            name="ck_weekly_plan_capacity_percentage",
        ),
        CheckConstraint(
            "reflection_difficulty IS NULL OR reflection_difficulty IN ('easy', 'normal', 'hard')",
            name="ck_weekly_plan_reflection_difficulty",
        ),
        CheckConstraint(
            "end_date >= start_date",
            name="ck_weekly_plan_date_range",
        ),
        UniqueConstraint(
            "user_id", "goal_id", "week_year", "week_number",
            name="uq_weekly_plan_user_goal_week",
        ),
    )


class WeeklyTask(ApiBase):
    """
    Individual learning or practice task for a week.
    Target: 3-6 tasks per week, 1-4 hours each.
    """

    __tablename__ = "weekly_tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    weekly_plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("weekly_plans.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    milestone_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("milestones.id", ondelete="SET NULL"),
        nullable=True,
    )
    resource_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    estimated_hours: Mapped[float] = mapped_column(Float, nullable=False, default=2.0)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Status: pending, completed, skipped, alternative
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", index=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # what the person logged, when it differs from the estimate
    actual_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # the person's own task, perhaps for a book or course of their own library
    is_own: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    library_item_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("library_items.id", ondelete="SET NULL"), nullable=True
    )

    # a day of the week (Saturday is 0), what comes first, and where the work is
    day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    important: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    url: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # Carry-over tracking (tasks moved blamelessly from previous week)
    is_carried_over: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    original_task_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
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
    weekly_plan: Mapped["WeeklyPlan"] = relationship(
        "WeeklyPlan", back_populates="tasks"
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'completed', 'skipped', 'alternative')",
            name="ck_weekly_task_status",
        ),
        CheckConstraint(
            "estimated_hours > 0",
            name="ck_weekly_task_hours_positive",
        ),
        CheckConstraint("day BETWEEN 0 AND 6", name="ck_weekly_task_day"),
    )


class BusyPeriod(ApiBase):
    """
    User-scheduled or system-suggested low-capacity period.
    Triggers honest, blameless timeline recalculation.
    """

    __tablename__ = "busy_periods"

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

    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Capacity percentage: 0, 25, 50 (100 is normal week, not busy)
    capacity_percentage: Mapped[int] = mapped_column(
        Integer, nullable=False, default=50
    )

    # Reason: exams, travel, holidays, personal, nowruz, ramadan
    reason: Mapped[str] = mapped_column(String(50), nullable=False)

    # True if automatically suggested based on Iranian calendar occasions
    is_suggested: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_accepted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "end_date >= start_date",
            name="ck_busy_period_dates_valid",
        ),
        CheckConstraint(
            "capacity_percentage IN (0, 25, 50)",
            name="ck_busy_period_capacity_reduced",
        ),
        CheckConstraint(
            "reason IN ('exams', 'travel', 'holidays', 'personal', 'nowruz', 'ramadan')",
            name="ck_busy_period_reason",
        ),
    )
