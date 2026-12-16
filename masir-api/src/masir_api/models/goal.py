"""
SQLAlchemy models for user goals and career path objectives.

Models:
- Goal: User's career objectives with constraints (hours, readiness target)
"""

import uuid
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import CheckConstraint, Date, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from masir_api.database import ApiBase

if TYPE_CHECKING:
    from masir_api.models.role import Role


class Goal(ApiBase):
    """
    User's career goal representing target role and commitment parameters.

    Constraints:
    - Weekly hours: 2-40 hours (enforces realistic planning)
    - Target readiness: 0.5-0.9 (50%-90%, never 100% guarantee)
    - Status transitions: active -> paused -> achieved/abandoned
    """

    __tablename__ = "goals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("roles.id"), nullable=False)

    # Goal lifecycle status
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        index=True
    )  # active, paused, achieved, abandoned

    # Weekly time commitment (2-40 hours constraint per spec)
    weekly_hours: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=10
    )

    # When the user intends to start working toward this goal
    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        default=date.today
    )

    # Target readiness threshold (0.5-0.9 range, default 0.7 per Constitution)
    target_readiness: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.7
    )

    # Coverage of the role's essential skills (0-1), written when the person's skills change
    current_readiness: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Set once, when readiness first reaches the person's own target
    readiness_reached_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # The person's own words, and the day they would like to be ready
    reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    ready_by: Mapped[date | None] = mapped_column(Date, nullable=True)

    # Which courses are offered first for the steps of this goal: language, highest price, kinds
    learning: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict, server_default="{}")

    # The organisation whose Core plan covers this goal, or none for the default plan
    billing_org_id: Mapped[str | None] = mapped_column(String(80), index=True, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False
    )

    # Relationships
    role: Mapped["Role"] = relationship("Role", lazy="selectin")

    __table_args__ = (
        CheckConstraint('weekly_hours >= 2 AND weekly_hours <= 40', name='ck_goal_weekly_hours_range'),
        CheckConstraint('target_readiness >= 0.5 AND target_readiness <= 0.9', name='ck_goal_target_readiness_range'),
    )

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        # Validate constraints
        if hasattr(self, 'weekly_hours') and self.weekly_hours is not None and not (2 <= self.weekly_hours <= 40):
            raise ValueError(f"Weekly hours must be between 2 and 40, got {self.weekly_hours}")

        if hasattr(self, 'target_readiness') and self.target_readiness is not None and not (0.5 <= self.target_readiness <= 0.9):
            raise ValueError(f"Target readiness must be between 0.5 and 0.9, got {self.target_readiness}")

    @property
    def is_active(self) -> bool:
        """Check if goal is currently in active state."""
        return self.status == "active"

    @property
    def allows_learning(self) -> bool:
        """Check if goal permits ongoing learning activities."""
        return self.status in ["active", "paused"]
