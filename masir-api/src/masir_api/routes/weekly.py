"""The weekly plan in the Jalali calendar, busy weeks and the calendar feed."""

import os
from uuid import UUID

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from masir_api.errors import not_found
from masir_api.routes.deps import GoalsReader, GoalsWriter, GoalsWriterHuman, Session, SettingsWriter
from masir_api.schemas.weekly_plan import (
    AdaptiveReplanningSuggestionResponse,
    BusyPeriodCreateRequest,
    BusyPeriodResponse,
    BusyWeekResponse,
    OwnTaskRequest,
    TaskChange,
    WeeklyPlanResponse,
    WeeklyReflectionRequest,
    WeeklyTaskCompleteRequest,
    WeeklyTaskResponse,
)
from masir_api.services import busy_period_service, ical_service, weekly_service
from masir_api.services.readiness_service import current_goal_id, owned_goal

router = APIRouter(prefix="/api/v1", tags=["weekly"])


@router.get("/weekly-plans/adaptive-review")
async def check_adaptive_review(
    who: GoalsReader, session: Session, goal_id: UUID | None = None
) -> AdaptiveReplanningSuggestionResponse:
    found = await current_goal_id(session, who.sub, goal_id)
    return await weekly_service.adaptive_review(session, await owned_goal(session, found, who.sub))


@router.get("/weekly-plans/{year}/{week}")
async def get_weekly_plan(
    year: int, week: int, who: GoalsReader, session: Session, goal_id: UUID | None = None
) -> WeeklyPlanResponse:
    """Tasks appear once a roadmap is active. Without ``goal_id`` this is the latest active goal."""
    weekly_service.week_bounds(year, week)
    goal = await current_goal_id(session, who.sub, goal_id)
    return weekly_service.plan_response(await weekly_service.weekly_plan(session, who.sub, goal, year, week))


@router.post("/weekly-plans/{year}/{week}/tasks", status_code=201)
async def add_own_task(
    year: int, week: int, request: OwnTaskRequest, who: GoalsWriterHuman, session: Session, goal_id: UUID | None = None
) -> WeeklyTaskResponse:
    """A task of the person's own, beside those of the roadmap."""
    weekly_service.week_bounds(year, week)
    goal = await current_goal_id(session, who.sub, goal_id)
    plan = await weekly_service.weekly_plan(session, who.sub, goal, year, week)
    task = await weekly_service.add_own_task(session, plan, who.sub, request)
    await session.commit()
    return WeeklyTaskResponse.model_validate(task)


@router.patch("/weekly-plans/{year}/{week}/tasks/{task_id}")
async def arrange_task(
    year: int, week: int, task_id: UUID, change: TaskChange, who: GoalsWriterHuman, session: Session
) -> WeeklyTaskResponse:
    """The day of a task, and whether it comes first. For the roadmap's tasks too."""
    task = await weekly_service.owned_task(session, task_id, who.sub)
    if (task.weekly_plan.week_year, task.weekly_plan.week_number) != (year, week):
        raise not_found("task")
    for name, value in change.model_dump(exclude_unset=True).items():
        setattr(task, name, value)
    await session.commit()
    return WeeklyTaskResponse.model_validate(task)


@router.post("/weekly-plans/{year}/{week}/tasks/{task_id}/next-week", status_code=201)
async def move_task_to_next_week(
    year: int, week: int, task_id: UUID, who: GoalsWriterHuman, session: Session
) -> WeeklyTaskResponse:
    task = await weekly_service.owned_task(session, task_id, who.sub)
    if (task.weekly_plan.week_year, task.weekly_plan.week_number) != (year, week):
        raise not_found("task")
    moved = await weekly_service.move_to_next_week(session, task, who.sub)
    await session.commit()
    return WeeklyTaskResponse.model_validate(moved)


@router.delete("/weekly-plans/{year}/{week}/tasks/{task_id}", status_code=204)
async def remove_own_task(year: int, week: int, task_id: UUID, who: GoalsWriterHuman, session: Session) -> Response:
    """Only a task the person added; one of the roadmap is skipped instead."""
    task = await weekly_service.owned_task(session, task_id, who.sub)
    if not task.is_own or (task.weekly_plan.week_year, task.weekly_plan.week_number) != (year, week):
        raise not_found("task")
    plan = task.weekly_plan
    plan.tasks.remove(task)
    plan.completed_hours = round(sum(weekly_service.hours_done(t) for t in plan.tasks), 2)
    await session.commit()
    return Response(status_code=204)


@router.post("/weekly-plans/{year}/{week}/tasks/{task_id}/complete")
async def complete_weekly_task(
    year: int, week: int, task_id: UUID, change: WeeklyTaskCompleteRequest, who: GoalsWriter, session: Session
) -> WeeklyTaskResponse:
    task = await weekly_service.owned_task(session, task_id, who.sub)
    if (task.weekly_plan.week_year, task.weekly_plan.week_number) != (year, week):
        raise not_found("task")
    await weekly_service.update_task(session, task, who.sub, change)
    await session.commit()
    return WeeklyTaskResponse.model_validate(task)


@router.post("/weekly-plans/{year}/{week}/busy")
async def mark_week_busy(
    year: int,
    week: int,
    request: BusyPeriodCreateRequest,
    who: GoalsWriter,
    session: Session,
    goal_id: UUID | None = None,
) -> BusyWeekResponse:
    weekly_service.week_bounds(year, week)
    goal = await current_goal_id(session, who.sub, goal_id)
    result = await busy_period_service.mark_busy(session, who.sub, goal, year, week, request)
    await session.commit()
    return result


@router.get("/goals/{goal_id}/busy-periods")
async def list_busy_periods(goal_id: UUID, who: GoalsReader, session: Session) -> list[BusyPeriodResponse]:
    await owned_goal(session, goal_id, who.sub)
    periods = await busy_period_service.busy_periods(session, goal_id)
    return [BusyPeriodResponse.model_validate(period) for period in periods]


@router.post("/weekly-plans/{year}/{week}/reflection")
async def record_week_reflection(
    year: int,
    week: int,
    reflection: WeeklyReflectionRequest,
    who: GoalsWriterHuman,
    session: Session,
    goal_id: UUID | None = None,
) -> WeeklyPlanResponse:
    weekly_service.week_bounds(year, week)
    goal = await current_goal_id(session, who.sub, goal_id)
    plan = await weekly_service.weekly_plan(session, who.sub, goal, year, week)
    await weekly_service.reflect(session, plan, who.sub, reflection)
    await session.commit()
    return weekly_service.plan_response(plan)


class CalendarFeedResponse(BaseModel):
    url: str


@router.post("/me/calendar-feed", status_code=201)
async def create_calendar_feed(who: SettingsWriter, session: Session) -> CalendarFeedResponse:
    """A private link for a calendar app, shown once. Making a new one turns the previous off."""
    token = await ical_service.rotate_feed(session, who.sub)
    await session.commit()
    base = os.environ.get("MASIR_API_URL", "http://localhost:9350").rstrip("/")
    return CalendarFeedResponse(url=f"{base}/api/v1/calendar/feed/{token}.ics")


@router.get("/me/calendar.ics")
async def download_calendar(who: GoalsReader, session: Session) -> Response:
    """The weekly plans as a file, for somebody who does not want a standing link."""
    return Response(
        await ical_service.calendar_feed(session, who.sub),
        media_type="text/calendar",
        headers={"Content-Disposition": 'attachment; filename="masir-calendar.ics"', "Cache-Control": "private, no-store"},
    )


@router.delete("/me/calendar-feed", status_code=204)
async def revoke_calendar_feed(who: SettingsWriter, session: Session) -> Response:
    await ical_service.revoke_feed(session, who.sub)
    await session.commit()
    return Response(status_code=204)


@router.get("/calendar/feed/{token}.ics")
async def get_calendar_feed(token: str, session: Session) -> Response:
    """Calendar apps cannot sign in: the secret in the link is the permission."""
    user_id = await ical_service.feed_owner(session, token)
    if user_id is None:
        raise HTTPException(401, "This calendar link is not valid")
    return Response(
        await ical_service.calendar_feed(session, user_id),
        media_type="text/calendar",
        headers={
            "Content-Disposition": 'attachment; filename="masir-calendar.ics"',
            "Cache-Control": "private, no-store",
        },
    )
