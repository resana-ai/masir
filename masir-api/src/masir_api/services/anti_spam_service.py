"""
Anti-Spam service and state machine for Masir nudges (T094).

Implements the spec rules:
- After 3 unresponded weeks, only a monthly "Do you want to continue?" check-in message
- Any response or login restores the normal routine
- 1-click pause suppresses all notifications
- Progressive cadence tapering prior to the 3-week threshold:
  - 0 unresponded: all nudges (plan + midweek + summary)
  - 1 unresponded: plan + summary (midweek dropped)
  - 2 unresponded: plan only
  - 3+ unresponded: monthly check-in only (at most once every 30 days)
"""

import enum
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.models.notification import AntiSpamTracker, NudgeKind

UNRESPONDED_WEEKS_THRESHOLD = 3
MONTHLY_CHECKIN_INTERVAL = timedelta(days=30)


class BackoffMode(enum.StrEnum):
    NORMAL = "normal"
    MONTHLY = "monthly"


@dataclass(frozen=True)
class AntiSpamState:
    consecutive_unresponded: int = 0
    is_paused: bool = False
    last_sent: datetime | None = None
    last_monthly_checkin_at: datetime | None = None
    last_response_at: datetime | None = None


@dataclass(frozen=True)
class DispatchDecision:
    allowed: bool
    reason: str | None = None
    next_allowed: datetime | None = None


def allowed_kinds(consecutive_unresponded: int) -> frozenset[NudgeKind]:
    """Calculate allowed nudge kinds according to unresponded weeks count."""
    if consecutive_unresponded < 0:
        raise ValueError("consecutive_unresponded must be non-negative")

    if consecutive_unresponded == 0:
        return frozenset({NudgeKind.WEEKLY_PLAN, NudgeKind.MIDWEEK, NudgeKind.WEEK_SUMMARY})
    elif consecutive_unresponded == 1:
        return frozenset({NudgeKind.WEEKLY_PLAN, NudgeKind.WEEK_SUMMARY})
    elif consecutive_unresponded == 2:
        return frozenset({NudgeKind.WEEKLY_PLAN})
    else:
        return frozenset({NudgeKind.MONTHLY_CHECKIN})


def backoff_mode(consecutive_unresponded: int) -> BackoffMode:
    return (
        BackoffMode.MONTHLY
        if consecutive_unresponded >= UNRESPONDED_WEEKS_THRESHOLD
        else BackoffMode.NORMAL
    )


def close_week(
    state: AntiSpamState,
    responded: bool,
    nudges_sent: bool = True,
) -> AntiSpamState:
    """Close the weekly cycle and update silence counter."""
    if not nudges_sent:
        return state

    if responded:
        return AntiSpamState(
            consecutive_unresponded=0,
            is_paused=state.is_paused,
            last_sent=state.last_sent,
            last_monthly_checkin_at=state.last_monthly_checkin_at,
            last_response_at=state.last_response_at,
        )

    return AntiSpamState(
        consecutive_unresponded=state.consecutive_unresponded + 1,
        is_paused=state.is_paused,
        last_sent=state.last_sent,
        last_monthly_checkin_at=state.last_monthly_checkin_at,
        last_response_at=state.last_response_at,
    )


def register_response(state: AntiSpamState, response_time: datetime) -> AntiSpamState:
    """Register user interaction (check-off, reflection, or settings save)."""
    return AntiSpamState(
        consecutive_unresponded=0,
        is_paused=state.is_paused,
        last_sent=state.last_sent,
        last_monthly_checkin_at=state.last_monthly_checkin_at,
        last_response_at=response_time,
    )


def pause(state: AntiSpamState) -> AntiSpamState:
    """1-click pause for all notifications."""
    return AntiSpamState(
        consecutive_unresponded=state.consecutive_unresponded,
        is_paused=True,
        last_sent=state.last_sent,
        last_monthly_checkin_at=state.last_monthly_checkin_at,
        last_response_at=state.last_response_at,
    )


def resume(state: AntiSpamState) -> AntiSpamState:
    """Resume notifications with a fresh unresponded count."""
    return AntiSpamState(
        consecutive_unresponded=0,
        is_paused=False,
        last_sent=state.last_sent,
        last_monthly_checkin_at=state.last_monthly_checkin_at,
        last_response_at=state.last_response_at,
    )


def record_sent(
    state: AntiSpamState,
    kind: NudgeKind,
    sent_at: datetime,
) -> AntiSpamState:
    """Record that a nudge was successfully sent."""
    last_monthly = (
        sent_at if kind == NudgeKind.MONTHLY_CHECKIN else state.last_monthly_checkin_at
    )
    return AntiSpamState(
        consecutive_unresponded=state.consecutive_unresponded,
        is_paused=state.is_paused,
        last_sent=sent_at,
        last_monthly_checkin_at=last_monthly,
        last_response_at=state.last_response_at,
    )


def decide_dispatch(
    state: AntiSpamState,
    kind: NudgeKind,
    now: datetime,
) -> DispatchDecision:
    """Evaluate whether a nudge of a given kind can be dispatched."""
    if state.is_paused:
        return DispatchDecision(allowed=False, reason="paused")

    allowed = allowed_kinds(state.consecutive_unresponded)

    if kind not in allowed:
        if state.consecutive_unresponded >= UNRESPONDED_WEEKS_THRESHOLD:
            return DispatchDecision(allowed=False, reason="monthly_backoff")
        elif kind == NudgeKind.MONTHLY_CHECKIN:
            return DispatchDecision(allowed=False, reason="not_in_backoff")
        else:
            return DispatchDecision(allowed=False, reason="tapered")

    if kind == NudgeKind.MONTHLY_CHECKIN and state.last_monthly_checkin_at is not None:
        elapsed = now - state.last_monthly_checkin_at
        if elapsed < MONTHLY_CHECKIN_INTERVAL:
            next_allowed = state.last_monthly_checkin_at + MONTHLY_CHECKIN_INTERVAL
            return DispatchDecision(
                allowed=False,
                reason="monthly_interval",
                next_allowed=next_allowed,
            )

    return DispatchDecision(allowed=True)


class AntiSpamService:
    """Database-backed service managing AntiSpamTracker records."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_tracker(
        self,
        user_id: str,
        notification_type: str = "weekly_cycle",
    ) -> AntiSpamTracker:
        stmt = select(AntiSpamTracker).where(
            AntiSpamTracker.user_id == user_id,
            AntiSpamTracker.notification_type == notification_type,
        )
        res = await self.session.execute(stmt)
        tracker = res.scalar_one_or_none()
        if not tracker:
            tracker = AntiSpamTracker(
                user_id=user_id,
                notification_type=notification_type,
                consecutive_unresponded=0,
                is_paused=False,
            )
            self.session.add(tracker)
            await self.session.flush()
        return tracker

    async def get_state(
        self,
        user_id: str,
        notification_type: str = "weekly_cycle",
    ) -> AntiSpamState:
        tracker = await self.get_or_create_tracker(user_id, notification_type)
        return AntiSpamState(
            consecutive_unresponded=tracker.consecutive_unresponded,
            is_paused=tracker.is_paused,
            last_sent=tracker.last_sent,
            last_monthly_checkin_at=tracker.last_monthly_checkin_at,
            last_response_at=tracker.last_response_at,
        )

    async def apply_state(
        self,
        user_id: str,
        state: AntiSpamState,
        notification_type: str = "weekly_cycle",
    ) -> AntiSpamTracker:
        tracker = await self.get_or_create_tracker(user_id, notification_type)
        tracker.consecutive_unresponded = state.consecutive_unresponded
        tracker.is_paused = state.is_paused
        tracker.last_sent = state.last_sent
        tracker.last_monthly_checkin_at = state.last_monthly_checkin_at
        tracker.last_response_at = state.last_response_at
        await self.session.flush()
        return tracker

    async def record_user_response(
        self,
        user_id: str,
        response_time: datetime | None = None,
    ) -> None:
        resp_dt = response_time or datetime.now(UTC)
        tracker = await self.get_or_create_tracker(user_id)
        tracker.consecutive_unresponded = 0
        tracker.last_response_at = resp_dt
        await self.session.flush()

    async def set_pause(self, user_id: str, is_paused: bool) -> None:
        tracker = await self.get_or_create_tracker(user_id)
        tracker.is_paused = is_paused
        if not is_paused:
            tracker.consecutive_unresponded = 0
        await self.session.flush()
