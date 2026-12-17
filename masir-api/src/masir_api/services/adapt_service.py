"""Changes Masir suggests for a plan: after missed weeks, for public holidays, and from a calendar file.

Rules, not a model. Nothing changes before the person says yes, and a no is remembered.
"""

import asyncio
import math
import re
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from typing import Any
from uuid import UUID

from dateutil.rrule import rrulestr
from icalendar import Calendar
from sqlalchemy import delete, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.errors import Problem, not_found
from masir_api.models import Goal, PlanChange, WeeklyPlan
from masir_api.schemas.adapt import CalendarCheckRequest, CalendarWeek
from masir_api.services.quota_service import lock_person
from masir_api.services.readiness_service import owned_goal
from masir_api.services.roadmap_service import push_back
from masir_api.services.weekly_service import PLAN_AHEAD, _capacity, find_plan, hours_of, refit, week_bounds
from masir_api.utils.jalali import get_jalali_week_info, get_week_saturday_and_friday, gregorian_to_jalali
from masir_api.workers.nudge_worker import DEFAULT_TIMEZONE, resolve_timezone

# Official holidays on fixed Jalali dates. The lunar ones move each year and are announced late, so they are not here.
HOLIDAYS = {
    (1, 1): "nowruz",
    (1, 2): "nowruz",
    (1, 3): "nowruz",
    (1, 4): "nowruz",
    (1, 12): "republic",
    (1, 13): "nature",
    (3, 14): "khordad14",
    (3, 15): "khordad15",
    (11, 22): "bahman22",
    (12, 29): "oil",
}
WEEKS = PLAN_AHEAD.days // 7
MISSED = 0.5  # a week with less than half of its hours done
MAX_REPEATED = 500
OLDEST = 2000  # a series that started earlier is read as one event: nobody plans around it
TOO_OFTEN = re.compile(r"FREQ=(?:SECONDLY|MINUTELY|HOURLY)", re.IGNORECASE)


def half(hours: float) -> float:
    return math.floor(hours * 2) / 2


def coming_weeks(today: date) -> list[tuple[int, int, date, date]]:
    saturday, _ = get_week_saturday_and_friday(today)
    starts = [saturday + timedelta(weeks=n) for n in range(WEEKS + 1)]
    return [(*get_jalali_week_info(start)[:2], start, start + timedelta(days=6)) for start in starts]


def holidays_between(start: date, end: date) -> list[tuple[date, str]]:
    """Holidays from Saturday to Thursday; Friday is a day off anyway."""
    found = []
    for n in range((end - start).days + 1):
        day = start + timedelta(days=n)
        jalali = gregorian_to_jalali(day)
        name = HOLIDAYS.get((jalali.month, jalali.day))
        if name and day.weekday() != 4:
            found.append((day, name))
    return found


async def _suggest(
    session: AsyncSession,
    goal: Goal,
    kind: str,
    year: int,
    week: int,
    before: float,
    after: float,
    details: dict[str, Any],
) -> None:
    """An open suggestion follows the plan; an answered one stays as it was answered."""
    figures = {"before": before, "after": after, "details": details}
    await session.execute(
        insert(PlanChange)
        .values(user_id=goal.user_id, goal_id=goal.id, kind=kind, week_year=year, week_number=week, **figures)
        .on_conflict_do_update(constraint="uq_plan_change", set_=figures, where=PlanChange.status == "proposed")
    )


async def _missed(session: AsyncSession, goal: Goal, today: date) -> None:
    """Hours of finished weeks that were mostly not done and that no earlier suggestion has counted."""
    settled = set(

            await session.execute(
                select(PlanChange.week_year, PlanChange.week_number).where(
                    PlanChange.goal_id == goal.id, PlanChange.kind == "missed", PlanChange.status != "proposed"
                )
            )

    )
    rows = await session.scalars(
        select(WeeklyPlan)
        .where(WeeklyPlan.goal_id == goal.id, WeeklyPlan.end_date < today, WeeklyPlan.target_hours > 0)
        .order_by(WeeklyPlan.start_date.desc())
        .limit(8)
    )
    lost: list[WeeklyPlan] = []
    for plan in rows.all():
        if (plan.week_year, plan.week_number) in settled:
            break  # everything before the last answer was part of that answer
        if plan.completed_hours < plan.target_hours * MISSED:
            lost.append(plan)
    old = delete(PlanChange).where(
        PlanChange.goal_id == goal.id, PlanChange.kind == "missed", PlanChange.status == "proposed"
    )
    if not lost:
        await session.execute(old)
        return
    await session.execute(
        old.where(or_(PlanChange.week_year != lost[0].week_year, PlanChange.week_number != lost[0].week_number))
    )
    hours = sum(plan.target_hours - plan.completed_hours for plan in lost)
    details = {"weeks": [{"year": p.week_year, "week": p.week_number} for p in lost]}
    latest = lost[0]
    extra = math.ceil(hours / goal.weekly_hours)
    await _suggest(session, goal, "missed", latest.week_year, latest.week_number, round(hours, 1), extra, details)


async def _holidays(session: AsyncSession, goal: Goal, today: date) -> None:
    for year, week, start, end in coming_weeks(today):
        days = holidays_between(max(start, today), end)
        if not days:
            continue
        before = await hours_of(session, goal, year, week, await _capacity(session, goal.id, start, end))
        after = half(before * (7 - len(days)) / 7)
        if after < before:
            details = {"days": [{"date": day.isoformat(), "name": name} for day, name in days]}
            await _suggest(session, goal, "holiday", year, week, before, after, details)


async def changes(session: AsyncSession, goal_id: UUID, user_id: str) -> list[PlanChange]:
    """Open suggestions, and the answers about weeks that are not over."""
    goal = await owned_goal(session, goal_id, user_id)
    today = date.today()
    if goal.status == "active":
        await lock_person(session, user_id)
        await _missed(session, goal, today)
        await _holidays(session, goal, today)
        await session.flush()
    this = get_jalali_week_info(today)[:2]
    rows = await session.scalars(
        select(PlanChange)
        .where(PlanChange.goal_id == goal_id)
        .order_by(PlanChange.week_year, PlanChange.week_number, PlanChange.kind)
    )
    return [c for c in rows.all() if (c.kind == "missed" and c.status == "proposed") or (c.week_year, c.week_number) >= this]


def _minutes(value: time) -> int:
    return value.hour * 60 + value.minute


def _local(value: date, zone: tzinfo) -> tuple[datetime, tzinfo]:
    """A calendar value as the clock shows it in its own zone. A whole day starts at midnight."""
    if not isinstance(value, datetime):
        value = datetime.combine(value, time())
    own = value.tzinfo or zone
    return value.replace(tzinfo=None), own


def _begins(event: Any, start: datetime, own: tzinfo, low: datetime, high: datetime) -> list[datetime]:
    """When an event starts between two moments, as the clock of its own zone shows it."""
    if "RRULE" not in event or start.year < OLDEST:
        return [start]
    rule = event["RRULE"]
    until = rule.pop("UNTIL", None)
    low, high = (moment.astimezone(own).replace(tzinfo=None) for moment in (low, high))
    if until:
        end, end_zone = _local(until[0], own)
        whole_day = not isinstance(until[0], datetime)
        limit = end + timedelta(days=1) if whole_day else end.replace(tzinfo=end_zone).astimezone(own).replace(tzinfo=None)
        high = min(high, limit)
    found = rrulestr(rule.to_ical().decode(), dtstart=start).between(low, high, inc=True)
    return list(found)


def busy_times(ics: str, first: datetime, last: datetime) -> list[tuple[datetime, datetime]]:
    """When the calendar is taken between two moments, repeated events included."""
    zone = resolve_timezone(DEFAULT_TIMEZONE)
    events: list[Any] = list(Calendar.from_ical(ics).walk("VEVENT"))  # any kind of value may stand in a file
    if sum("RRULE" in event for event in events) > MAX_REPEATED:
        raise ValueError("too many repeated events")
    moved = [(str(e.get("UID")), _local(e["RECURRENCE-ID"].dt, zone)[0]) for e in events if "RECURRENCE-ID" in e]
    busy = []
    for event in events:
        free = str(event.get("TRANSP", "")).upper() == "TRANSPARENT"
        if "DTSTART" not in event or free or str(event.get("STATUS", "")).upper() == "CANCELLED":
            continue
        original = event["DTSTART"].dt
        start, own = _local(original, zone)
        if "DTEND" in event:
            end, end_zone = _local(event["DTEND"].dt, own)
            length = end.replace(tzinfo=end_zone) - start.replace(tzinfo=own)
        else:
            length = event["DURATION"].dt if "DURATION" in event else timedelta(days=not isinstance(original, datetime))
        if length <= timedelta():
            continue
        parts = event.get("EXDATE", [])
        gone = {_local(v.dt, zone)[0] for part in (parts if isinstance(parts, list) else [parts]) for v in part.dts}
        if "RECURRENCE-ID" not in event:
            gone |= {at for uid, at in moved if uid == str(event.get("UID"))}
        for begin in _begins(event, start, own, first - length, last):
            at = begin.replace(tzinfo=own).astimezone(zone)
            if begin not in gone and at < last and at + length > first:
                busy.append((at, at + length))
    return sorted(busy)


def free_hours(busy: list[tuple[datetime, datetime]], start: date, end: date, request: CalendarCheckRequest) -> float:
    """Hours of the person's study times that no event covers."""
    zone = resolve_timezone(DEFAULT_TIMEZONE)
    free = 0.0
    for n in range((end - start).days + 1):
        day = start + timedelta(days=n)
        if (day.weekday() + 2) % 7 not in request.weekdays:  # Saturday is 0, as everywhere in the API
            continue
        at, until = datetime.combine(day, request.start, zone), datetime.combine(day, request.end, zone)
        for begins, ends in busy:
            if ends <= at or begins >= until:
                continue
            free += max(0.0, (begins - at).total_seconds())
            at = max(at, ends)
        free += max(0.0, (until - at).total_seconds())
    return free / 3600


async def check_calendar(
    session: AsyncSession, goal_id: UUID, user_id: str, request: CalendarCheckRequest
) -> list[CalendarWeek]:
    """Reads the file once and keeps only the hours it leaves. Older calendar suggestions are replaced."""
    goal = await owned_goal(session, goal_id, user_id)
    if goal.status != "active":
        raise Problem(409, "goal-not-active", "Resume the goal first")
    if TOO_OFTEN.search(request.ics):
        raise Problem(422, "calendar-unreadable", "Events that repeat within a day cannot be read")
    today = date.today()
    weeks = coming_weeks(today)[:WEEKS]
    try:
        zone = resolve_timezone(DEFAULT_TIMEZONE)
        first, last = datetime.combine(today, time(), zone), datetime.combine(weeks[-1][3] + timedelta(days=1), time(), zone)
        busy = await asyncio.to_thread(busy_times, request.ics, first, last)
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        raise Problem(422, "calendar-unreadable", "This is not a calendar file Masir can read") from exc
    await lock_person(session, user_id)
    await session.execute(
        delete(PlanChange).where(
            PlanChange.goal_id == goal_id, PlanChange.kind == "calendar", PlanChange.status != "accepted"
        )
    )
    result = []
    for year, week, start, end in weeks:
        hours = free_hours(busy, max(start, today), end, request)
        before = await hours_of(session, goal, year, week, await _capacity(session, goal_id, start, end))
        after = half(hours)
        if after < before:
            await _suggest(session, goal, "calendar", year, week, before, after, {"free_hours": round(hours, 1)})
        result.append(
            CalendarWeek(
                week_year=year, week_number=week, start_date=start, free_hours=round(hours, 1), planned_hours=before
            )
        )
    return result


async def decide(session: AsyncSession, change_id: UUID, user_id: str, *, accept: bool) -> PlanChange:
    """A week can be changed back until it is over; an extended estimate stays."""
    await lock_person(session, user_id)
    change = await session.scalar(
        select(PlanChange).where(PlanChange.id == change_id, PlanChange.user_id == user_id).with_for_update()
    )
    if change is None:
        raise not_found("plan-change")
    wanted = "accepted" if accept else "declined"
    if change.status == wanted:
        return change
    if change.kind == "missed":
        if change.status == "accepted":
            raise Problem(409, "change-settled", "The estimate was already extended")
        if accept:
            await push_back(session, change.goal_id, change.after)
    elif week_bounds(change.week_year, change.week_number)[1] < date.today():
        raise Problem(422, "invalid-week", "This week is over")
    change.status, change.decided_at = wanted, datetime.now(UTC)
    await session.flush()
    if change.kind != "missed":
        await _apply(session, change)
    return change


async def _apply(session: AsyncSession, change: PlanChange) -> None:
    plan = await find_plan(session, change.goal_id, change.week_year, change.week_number)
    if plan is None:
        return  # the week is planned with these hours when it is first opened
    goal = await owned_goal(session, change.goal_id, change.user_id)
    hours = await hours_of(session, goal, plan.week_year, plan.week_number, plan.capacity_percentage)
    if hours > plan.target_hours and all(task.status == "pending" for task in plan.tasks):
        for task in [t for t in plan.tasks if not t.is_own and not t.is_carried_over]:
            plan.tasks.remove(task)  # filled again for the longer week when it is next opened
    refit(plan, hours)
