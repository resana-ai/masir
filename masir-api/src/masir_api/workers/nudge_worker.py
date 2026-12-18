"""Reminders: when they are due in the person's own time, and sending them through Resana Core.

The Persian week runs Saturday=0 to Friday=6. Quiet hours (default 22:30 to 07:30) push a reminder to their end.
A row in ``user_notifications`` is reserved before Core is called and its key is sent along, so a reminder that is
retried after a crash or an outage still arrives once.
"""

import logging
import os
import zoneinfo
from datetime import UTC, date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.core import get_core
from masir_api.core_client import CoreError
from masir_api.models import AntiSpamTracker, Goal, NudgeKind, NudgeSettings, Roadmap, UserNotification, WeeklyPlan
from masir_api.services.anti_spam_service import (
    UNRESPONDED_WEEKS_THRESHOLD,
    AntiSpamService,
    close_week,
    decide_dispatch,
    record_sent,
)
from masir_api.services.quota_service import TIER_DEFAULTS, consume
from masir_api.services.readiness_service import current_goal_id
from masir_api.services.weekly_service import weekly_plan
from masir_api.utils.jalali import get_jalali_week_info, get_week_saturday_and_friday

logger = logging.getLogger(__name__)

# Default Quiet Hours: 22:30 to 07:30
DEFAULT_QUIET_START = time(22, 30)
DEFAULT_QUIET_END = time(7, 30)
DEFAULT_TIMEZONE = "Asia/Tehran"
TEHRAN_FALLBACK_OFFSET = timezone(timedelta(hours=3, minutes=30))


def resolve_timezone(tz_name: str | None) -> timezone | zoneinfo.ZoneInfo:
    """Safely resolve timezone name with resilient fallback to Asia/Tehran."""
    if not tz_name:
        tz_name = DEFAULT_TIMEZONE
    try:
        return zoneinfo.ZoneInfo(tz_name)
    except Exception:
        if tz_name == DEFAULT_TIMEZONE:
            return TEHRAN_FALLBACK_OFFSET
        try:
            return zoneinfo.ZoneInfo(DEFAULT_TIMEZONE)
        except Exception:
            return TEHRAN_FALLBACK_OFFSET


def to_user_local(dt: datetime, tz_name: str) -> datetime:
    """Convert an aware UTC datetime to the user's local timezone."""
    if dt.tzinfo is None:
        raise ValueError("Datetime must be timezone-aware")
    tz = resolve_timezone(tz_name)
    return dt.astimezone(tz)


def is_within_quiet_hours(
    t: time,
    start: time = DEFAULT_QUIET_START,
    end: time = DEFAULT_QUIET_END,
) -> bool:
    """
    Check if a local wall-clock time falls inside quiet hours.
    If start == end, quiet hours are disabled.
    Handles overnight wrap (e.g. 22:30 to 07:30).
    """
    if start == end:
        return False

    if start < end:
        return start <= t < end
    else:
        # Overnight wrap (22:30 -> 07:30)
        return t >= start or t < end


def defer_past_quiet_hours(
    utc_dt: datetime,
    tz_name: str = DEFAULT_TIMEZONE,
    start: time = DEFAULT_QUIET_START,
    end: time = DEFAULT_QUIET_END,
) -> datetime:
    """
    If utc_dt lands inside quiet hours for the given timezone,
    defer it to the quiet hours end time (07:30), returning an aware UTC datetime.
    """
    local = to_user_local(utc_dt, tz_name)
    if not is_within_quiet_hours(local.time(), start, end):
        return utc_dt

    # If local time is past start (e.g. 23:00), end time belongs to next day
    target_date = local.date() + timedelta(days=1) if local.time() >= start else local.date()

    tz = resolve_timezone(tz_name)
    deferred_local = datetime.combine(target_date, end, tzinfo=tz)
    return deferred_local.astimezone(UTC)


def compute_next_occurrence(
    now_utc: datetime,
    tz_name: str,
    jalali_weekday: int,
    local_time: time,
) -> datetime:
    """
    Compute next occurrence for a given Jalali weekday and local time.
    Jalali weekday convention:
    0: Saturday
    1: Sunday
    2: Monday
    3: Tuesday
    4: Wednesday
    5: Thursday
    6: Friday
    """
    if not (0 <= jalali_weekday <= 6):
        raise ValueError("jalali_weekday must be between 0 and 6")

    local_now = to_user_local(now_utc, tz_name)
    # Python weekday: Mon=0, Tue=1, Wed=2, Thu=3, Fri=4, Sat=5, Sun=6
    # Map Python weekday to Jalali weekday (Sat=0 .. Fri=6)
    curr_jalali_w = (local_now.weekday() + 2) % 7

    days_ahead = (jalali_weekday - curr_jalali_w) % 7
    candidate_date = local_now.date() + timedelta(days=days_ahead)
    tz = resolve_timezone(tz_name)
    candidate_local = datetime.combine(candidate_date, local_time, tzinfo=tz)

    if candidate_local <= local_now:
        candidate_date += timedelta(days=7)
        candidate_local = datetime.combine(candidate_date, local_time, tzinfo=tz)

    return candidate_local.astimezone(UTC)


# ---------------------------------------------------------------- sending

SEND_WINDOW = timedelta(hours=3)  # a reminder later than this is not worth sending
PLAN_PATH = "/week"

TEXTS: dict[str, dict[NudgeKind, tuple[str, str]]] = {
    "fa": {
        NudgeKind.WEEKLY_PLAN: ("برنامهٔ این هفته", "{total} کار برای این هفته آماده است."),
        NudgeKind.MIDWEEK: ("وسط هفته", "{done} کار از {total} کار انجام شده؛ اگر هفته شلوغ است، آن را سبک‌تر کنید."),
        NudgeKind.WEEK_SUMMARY: ("جمع‌بندی هفته", "این هفته {done} کار از {total} کار انجام شد. هفته چطور بود؟"),
        NudgeKind.MONTHLY_CHECKIN: ("می‌خواهید ادامه دهید؟", "پیشرفت شما سر جایش است. هر وقت خواستید، از همان‌جا ادامه دهید."),
    },
    "en": {
        NudgeKind.WEEKLY_PLAN: ("This week's plan", "{total} tasks are ready for this week."),
        NudgeKind.MIDWEEK: ("Midweek", "{done} of {total} tasks are done. If the week is busy, make it lighter."),
        NudgeKind.WEEK_SUMMARY: ("Week summary", "{done} of {total} tasks were done this week. How was it?"),
        NudgeKind.MONTHLY_CHECKIN: ("Would you like to continue?", "Your progress is kept. Pick it up whenever you want."),
    },
}


async def notification_settings(session: AsyncSession, user_id: str) -> NudgeSettings:
    """The person's settings, created with the defaults on first use. The caller commits."""
    await session.execute(insert(NudgeSettings).values(user_id=user_id).on_conflict_do_nothing())
    return await session.get_one(NudgeSettings, user_id)


def due_kinds(settings: NudgeSettings, now: datetime) -> list[NudgeKind]:
    """What should go out now, after quiet hours moved it."""
    slots = [
        (NudgeKind.WEEKLY_PLAN, settings.weekly_plan_enabled, settings.weekly_plan_weekday, settings.weekly_plan_time),
        (NudgeKind.MIDWEEK, settings.midweek_enabled, settings.midweek_weekday, settings.midweek_time),
        (NudgeKind.WEEK_SUMMARY, settings.summary_enabled, settings.summary_weekday, settings.summary_time),
    ]
    due = []
    for kind, enabled, weekday, at in slots:
        planned = compute_next_occurrence(now - timedelta(days=1), settings.timezone, weekday, at)
        send_at = defer_past_quiet_hours(
            planned, settings.timezone, settings.quiet_hours_start, settings.quiet_hours_end
        )
        if enabled and send_at <= now < send_at + SEND_WINDOW:
            due.append(kind)
    return due


async def close_last_week(session: AsyncSession, tracker: AntiSpamTracker, today: date) -> None:
    """Once a week: did the person react to last week's reminders?"""
    saturday, _ = get_week_saturday_and_friday(today)
    code = get_jalali_week_info(saturday - timedelta(days=7))[2]
    if tracker.closed_week == code:
        return
    since = datetime.combine(saturday - timedelta(days=7), time(), tzinfo=UTC)
    sent = await session.scalar(
        select(func.count(UserNotification.id)).where(
            UserNotification.user_id == tracker.user_id,
            UserNotification.sent_at >= since,
            UserNotification.sent_at < since + timedelta(days=7),
        )
    )
    service = AntiSpamService(session)
    responded = tracker.last_response_at is not None and tracker.last_response_at >= since
    state = close_week(await service.get_state(tracker.user_id), responded=responded, nudges_sent=bool(sent))
    await service.apply_state(tracker.user_id, state)
    tracker.closed_week = code


async def tick(session: AsyncSession, now: datetime | None = None) -> int:
    """Send what is due to everybody who follows a roadmap. Returns how many Core accepted."""
    now = now or datetime.now(UTC)
    people = await session.scalars(
        select(Goal.user_id)
        .join(Roadmap, Roadmap.goal_id == Goal.id)
        .where(Goal.status == "active", Roadmap.status == "active")
        .distinct()
    )
    sent = 0
    for user_id in people.all():
        try:
            sent += await _remind(session, user_id, now)
        except Exception:
            logger.exception("reminder failed")
            await session.rollback()
    return sent


async def _remind(session: AsyncSession, user_id: str, now: datetime) -> int:
    settings = await notification_settings(session, user_id)
    service = AntiSpamService(session)
    tracker = await service.get_or_create_tracker(user_id)
    today = to_user_local(now, settings.timezone).date()
    await close_last_week(session, tracker, today)
    await session.commit()
    sent = 0
    for due in due_kinds(settings, now):
        kind = due
        if kind is NudgeKind.WEEKLY_PLAN and tracker.consecutive_unresponded >= UNRESPONDED_WEEKS_THRESHOLD:
            kind = NudgeKind.MONTHLY_CHECKIN
        if decide_dispatch(await service.get_state(user_id), kind, now).allowed:
            sent += await _send(session, settings, kind, now, today)
    return sent


async def _send(session: AsyncSession, settings: NudgeSettings, kind: NudgeKind, now: datetime, today: date) -> int:
    user_id = settings.user_id
    counts = await _week_counts(session, user_id, today)
    if kind is not NudgeKind.MONTHLY_CHECKIN and not counts["total"]:
        return 0  # nothing to remind about
    if kind is NudgeKind.MIDWEEK and counts["done"] == counts["total"]:
        return 0
    code = get_jalali_week_info(today)[2]
    title, text = TEXTS[settings.locale][kind]
    text = text.format(**counts)
    key = f"nudge:{user_id}:{code}:{kind.value}"
    reserved = await session.scalar(
        insert(UserNotification)
        .values(
            user_id=user_id,
            template_key=kind.template_key,
            kind=kind.value,
            channel=await _channel(session, settings, key),
            locale=settings.locale,
            title=title,
            content=text,
            variables={"week_code": code, **counts},
            dedup_key=key,
            scheduled_at=now,
            status="pending",
        )
        .on_conflict_do_nothing(constraint="uq_user_notification_dedup_key")
        .returning(UserNotification.id)
    )
    await session.commit()
    row = await session.scalar(
        select(UserNotification).where(UserNotification.dedup_key == key).with_for_update(skip_locked=True)
    )
    if row is None or row.status == "sent":
        await session.commit()
        return 0
    if reserved is None:
        logger.info("retrying reminder %s", row.id)
    web = os.environ.get("MASIR_WEB_URL", "http://localhost:3350").rstrip("/")
    try:
        row.comms_notification_id = await get_core().remind(
            user_id=user_id,
            title=row.title,
            text=row.content,
            link=f"{web}{PLAN_PATH}",
            channels=[row.channel],
            kind=kind.template_key,
            key=key,
        )
    except CoreError as exc:  # stays unsent; the next tick inside the window tries again with the same key
        row.status, row.failure_reason = "failed", (exc.code or str(exc.status))[:100]
        await session.commit()
        return 0
    row.status, row.failure_reason, row.sent_at = "sent", None, now
    service = AntiSpamService(session)
    await service.apply_state(user_id, record_sent(await service.get_state(user_id), kind, now))
    await session.commit()
    return 1


async def _channel(session: AsyncSession, settings: NudgeSettings, key: str) -> str:
    """The chosen channel. SMS only when the person turned it on and this month's allowance is not used up."""
    if settings.channel == "push":
        return "in_app"
    if settings.channel != "sms":
        return settings.channel
    exists = await session.scalar(select(UserNotification.id).where(UserNotification.dedup_key == key))
    allowed = settings.sms_enabled and (
        exists or await consume(session, settings.user_id, "sms_reminders", TIER_DEFAULTS["free"]["sms_reminders"])
    )
    return "sms" if allowed else "in_app"


async def _week_counts(session: AsyncSession, user_id: str, today: date) -> dict[str, int]:
    """Real counts of this week's tasks. The plan is made here when the person has not opened it yet."""
    year, week, _ = get_jalali_week_info(today)
    plan: WeeklyPlan = await weekly_plan(session, user_id, await current_goal_id(session, user_id), year, week)
    done = sum(task.status != "pending" for task in plan.tasks)
    return {"total": len(plan.tasks), "done": done}
