"""Busy weeks: fewer hours for a while, a later estimate, and no lost progress."""

from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.errors import Problem
from masir_api.models import BusyPeriod, WeeklyPlan
from masir_api.schemas.weekly_plan import BusyPeriodCreateRequest, BusyWeekResponse, NewEstimate
from masir_api.services.anti_spam_service import AntiSpamService
from masir_api.services.quota_service import lock_person
from masir_api.services.readiness_service import owned_goal
from masir_api.services.roadmap_service import push_back
from masir_api.services.weekly_service import hours_of, week_bounds

LONGEST_DAYS = 12 * 7


async def mark_busy(
    session: AsyncSession, user_id: str, goal_id: UUID, year: int, week: int, request: BusyPeriodCreateRequest
) -> BusyWeekResponse:
    """Marking the same dates again replaces the earlier mark. The caller commits."""
    week_start, week_end = week_bounds(year, week)
    start, end = request.start_date or week_start, request.end_date or week_end
    if end < start or (end - start).days >= LONGEST_DAYS or start > week_end or end < week_start:
        raise Problem(422, "invalid-week", "The busy period must include this week and last at most 12 weeks")
    if end < date.today():
        raise Problem(422, "invalid-week", "A past week cannot be marked busy")
    await lock_person(session, user_id)
    goal = await owned_goal(session, goal_id, user_id)
    period = await session.scalar(
        select(BusyPeriod)
        .where(BusyPeriod.goal_id == goal_id, BusyPeriod.start_date == start, BusyPeriod.end_date == end)
        .limit(1)
    )
    roadmap = None
    if period:
        period.capacity_percentage, period.reason = request.capacity_percentage, request.reason
    else:
        session.add(
            BusyPeriod(
                user_id=user_id,
                goal_id=goal_id,
                start_date=start,
                end_date=end,
                capacity_percentage=request.capacity_percentage,
                reason=request.reason,
            )
        )
        weeks = ((end - start).days + 1) / 7
        roadmap = await push_back(session, goal_id, weeks * (100 - request.capacity_percentage) / 100)
    plans = await session.scalars(
        select(WeeklyPlan).where(
            WeeklyPlan.goal_id == goal_id,
            WeeklyPlan.start_date <= end,
            WeeklyPlan.end_date >= start,
            WeeklyPlan.end_date >= date.today(),
        )
    )
    updated = plans.all()
    for plan in updated:
        plan.capacity_percentage = request.capacity_percentage
        plan.target_hours = await hours_of(session, goal, plan.week_year, plan.week_number, request.capacity_percentage)
        if plan.status != "completed":
            plan.status = "busy"
    await AntiSpamService(session).record_user_response(user_id)
    return BusyWeekResponse(
        week_updated=bool(updated),
        roadmap_adjusted=roadmap is not None,
        new_estimate=NewEstimate(min_weeks=roadmap.estimated_weeks_min, max_weeks=roadmap.estimated_weeks_max)
        if roadmap
        else None,
    )


async def busy_periods(session: AsyncSession, goal_id: UUID) -> list[BusyPeriod]:
    rows = await session.scalars(
        select(BusyPeriod).where(BusyPeriod.goal_id == goal_id).order_by(BusyPeriod.start_date)
    )
    return list(rows.all())
