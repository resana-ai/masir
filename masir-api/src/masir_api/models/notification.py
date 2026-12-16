"""
SQLAlchemy models for multi-channel notifications and anti-spam tracking.

Models:
- UserNotification: Ledger of every scheduled/sent nudge (audit + dedup + export)
- AntiSpamTracker: Per-user unresponded-week counter, pause flag, and next allowed send
- NudgeSettings: Per-user reminder schedule, channel, quiet hours (spec `NudgeSettings`)

Constitution alignment:
- Principle I: Templates carry no fake urgency, blame, or guarantee language
- Principle II: Notification ledger stores template variables only (no free-text PII);
  everything here is exported and purged with the account
"""

import enum
import uuid
from datetime import UTC, datetime, time
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from masir_api.database import ApiBase


def _utcnow() -> datetime:
    return datetime.now(UTC)


class NudgeKind(enum.StrEnum):
    """Kinds of scheduled nudges sent by `masir-nudges` (spec Notifications table)."""

    WEEKLY_PLAN = "weekly_plan"  # Saturday at chosen time (default 08:00)
    MIDWEEK = "midweek"  # one midweek reminder (default Tuesday 19:00)
    WEEK_SUMMARY = "week_summary"  # end-of-week summary (default Friday 20:00)
    MONTHLY_CHECKIN = "monthly_checkin"  # anti-spam: "Do you want to continue?"

    @property
    def template_key(self) -> str:
        """Core `comms` template identifier for this nudge kind."""
        return NUDGE_TEMPLATE_KEYS[self]


NUDGE_TEMPLATE_KEYS: dict[NudgeKind, str] = {
    NudgeKind.WEEKLY_PLAN: "masir-weekly-plan",
    NudgeKind.MIDWEEK: "masir-midweek",
    NudgeKind.WEEK_SUMMARY: "masir-week-summary",
    NudgeKind.MONTHLY_CHECKIN: "masir-monthly-checkin",
}


class NotificationChannel(enum.StrEnum):
    """Delivery channels available through Core `comms`."""

    BALE = "bale"
    TELEGRAM = "telegram"
    EMAIL = "email"
    PUSH = "push"
    SMS = "sms"
    IN_APP = "in_app"


CHANNEL_VALUES_SQL = "('in_app', 'email', 'bale', 'telegram', 'sms', 'push')"


class UserNotification(ApiBase):
    """
    Ledger entry for a single nudge to a user.

    `dedup_key` mirrors the Valkey lock `nudge:{user}:{week}:{kind}` so that a
    duplicate send is impossible even if Valkey is flushed.
    """

    __tablename__ = "user_notifications"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    template_key: Mapped[str] = mapped_column(String(100), nullable=False)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)
    channel: Mapped[str] = mapped_column(String(20), nullable=False)
    locale: Mapped[str] = mapped_column(String(5), nullable=False, default="fa")
    title: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    variables: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    dedup_key: Mapped[str] = mapped_column(String(200), nullable=False)
    comms_notification_id: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", index=True
    )
    failure_reason: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'sent', 'failed', 'cancelled')",
            name="ck_user_notification_status",
        ),
        CheckConstraint(
            f"channel IN {CHANNEL_VALUES_SQL}",
            name="ck_user_notification_channel",
        ),
        UniqueConstraint("dedup_key", name="uq_user_notification_dedup_key"),
        Index("ix_user_notification_user_scheduled", "user_id", "scheduled_at"),
    )


class AntiSpamTracker(ApiBase):
    """
    Per-user anti-spam state for the weekly nudge cycle.

    After 3 consecutive unresponded weeks only a monthly check-in is sent;
    any response or login resets `consecutive_unresponded` to 0.
    Cleaned up after 90 days of inactivity (data-model retention rule).
    """

    __tablename__ = "anti_spam_trackers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    notification_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="weekly_cycle"
    )
    last_sent: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_monthly_checkin_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_response_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    consecutive_unresponded: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    is_paused: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # the last Jalali week whose response was counted, so a week is counted once
    closed_week: Mapped[str | None] = mapped_column(String(10), nullable=True)
    next_allowed: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "consecutive_unresponded >= 0",
            name="ck_anti_spam_unresponded_non_negative",
        ),
        UniqueConstraint(
            "user_id", "notification_type", name="uq_anti_spam_user_type"
        ),
    )


class NudgeSettings(ApiBase):
    """
    Per-user reminder configuration (spec entity `NudgeSettings`).

    Weekdays use the Jalali convention: 0 = Saturday ... 6 = Friday.
    Defaults: plan Saturday 08:00, midweek Tuesday 19:00, summary Friday 20:00,
    quiet hours 22:30-07:30, timezone Asia/Tehran.
    """

    __tablename__ = "nudge_settings"

    user_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    channel: Mapped[str] = mapped_column(String(20), nullable=False, default="bale")
    locale: Mapped[str] = mapped_column(String(5), nullable=False, default="fa")
    timezone: Mapped[str] = mapped_column(
        String(64), nullable=False, default="Asia/Tehran"
    )

    weekly_plan_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    weekly_plan_weekday: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    weekly_plan_time: Mapped[time] = mapped_column(
        Time, nullable=False, default=time(8, 0)
    )

    midweek_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    midweek_weekday: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    midweek_time: Mapped[time] = mapped_column(Time, nullable=False, default=time(19, 0))

    summary_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    summary_weekday: Mapped[int] = mapped_column(Integer, nullable=False, default=6)
    summary_time: Mapped[time] = mapped_column(Time, nullable=False, default=time(20, 0))

    quiet_hours_start: Mapped[time] = mapped_column(
        Time, nullable=False, default=time(22, 30)
    )
    quiet_hours_end: Mapped[time] = mapped_column(
        Time, nullable=False, default=time(7, 30)
    )

    sms_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            f"channel IN {CHANNEL_VALUES_SQL}",
            name="ck_nudge_settings_channel",
        ),
        CheckConstraint(
            "weekly_plan_weekday BETWEEN 0 AND 6 "
            "AND midweek_weekday BETWEEN 0 AND 6 "
            "AND summary_weekday BETWEEN 0 AND 6",
            name="ck_nudge_settings_weekdays",
        ),
        CheckConstraint("locale IN ('fa', 'en')", name="ck_nudge_settings_locale"),
    )
