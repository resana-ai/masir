"""What a person did in one Jalali month, and a page of it they may share."""

import hashlib
import secrets
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID

import jdatetime
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.errors import Problem, not_found
from masir_api.models import (
    Goal,
    LibraryItem,
    Milestone,
    ReadinessSnapshot,
    Roadmap,
    SharedMonth,
    SkillEvidence,
    WeeklyPlan,
)
from masir_api.schemas.review import (
    MonthFacts,
    MonthItem,
    MonthMilestone,
    MonthReadiness,
    MonthReview,
    MonthShare,
    SharedMonthPage,
)
from masir_api.services.card_service import today
from masir_api.workers.nudge_worker import DEFAULT_TIMEZONE, resolve_timezone, to_user_local


def _bounds(year: int, month: int) -> tuple[date, date, datetime, datetime]:
    if not (1 <= month <= 12 and 1390 <= year <= 1500):
        raise not_found("month")
    first = jdatetime.date(year, month, 1).togregorian()
    following = jdatetime.date(year + month // 12, month % 12 + 1, 1).togregorian()
    if first > today():
        raise not_found("month")
    zone = resolve_timezone(DEFAULT_TIMEZONE)
    start, end = (datetime.combine(day, time(), tzinfo=zone) for day in (first, following))
    return first, following - timedelta(days=1), start, end


def _day(at: datetime) -> date:
    return to_user_local(at, DEFAULT_TIMEZONE).date()


async def facts(session: AsyncSession, user_id: str, year: int, month: int) -> MonthFacts:
    first, last, start, end = _bounds(year, month)
    # a week belongs to the month in which it begins, so no task is counted twice
    plans = await session.scalars(
        select(WeeklyPlan)
        .where(WeeklyPlan.user_id == user_id, WeeklyPlan.start_date.between(first, last))
        .options(selectinload(WeeklyPlan.tasks))
    )
    tasks = [task for plan in plans.all() for task in plan.tasks]
    done = [task for task in tasks if task.status in ("completed", "alternative")]
    milestones = await session.scalars(
        select(Milestone)
        .join(Roadmap)
        .where(
            Roadmap.user_id == user_id,
            Milestone.status == "completed",
            Milestone.completed_at >= start,
            Milestone.completed_at < end,
        )
        .order_by(Milestone.completed_at)
    )
    reached = milestones.all()
    proof = await session.execute(
        select(SkillEvidence.ref_id, SkillEvidence.details).where(
            SkillEvidence.user_id == user_id,
            SkillEvidence.source == "milestone",
            SkillEvidence.ref_id.in_([str(one.id) for one in reached]),
        )
    )
    links = {ref_id: details.get("project_url") for ref_id, details in proof.all() if details.get("project_url")}
    items = await session.scalars(
        select(LibraryItem)
        .where(LibraryItem.user_id == user_id, LibraryItem.finished_at >= start, LibraryItem.finished_at < end)
        .order_by(LibraryItem.finished_at)
    )
    measured = await session.execute(
        select(ReadinessSnapshot.goal_id, ReadinessSnapshot.readiness_percentage)
        .where(
            ReadinessSnapshot.user_id == user_id,
            ReadinessSnapshot.recorded_at >= start,
            ReadinessSnapshot.recorded_at < end,
        )
        .order_by(ReadinessSnapshot.recorded_at)
    )
    by_goal: dict[UUID, list[float]] = {}
    for goal_id, value in measured.all():
        by_goal.setdefault(goal_id, []).append(value)
    goals = await session.scalars(
        select(Goal).where(Goal.id.in_(by_goal)).options(selectinload(Goal.role)).order_by(Goal.created_at)
    )
    return MonthFacts(
        year=year,
        month=month,
        starts_on=first,
        ends_on=last,
        tasks_done=len(done),
        tasks_planned=len(tasks),
        hours_done=round(
            sum(task.actual_minutes / 60 if task.actual_minutes is not None else task.estimated_hours for task in done), 1
        ),
        hours_are_planned=any(task.actual_minutes is None for task in done),
        milestones=[
            MonthMilestone(title=one.title, completed_on=_day(one.completed_at), project_url=links.get(str(one.id)))
            for one in reached
            if one.completed_at
        ],
        finished=[
            MonthItem(title=one.title, finished_on=_day(one.finished_at), certificate_url=one.certificate_url)
            for one in items.all()
            if one.finished_at
        ],
        readiness=[
            MonthReadiness(
                role_title_fa=goal.role.title_fa,
                role_title_en=goal.role.title_en,
                first=by_goal[goal.id][0],
                last=by_goal[goal.id][-1],
            )
            for goal in goals.all()
        ],
    )


async def review(session: AsyncSession, user_id: str, year: int, month: int) -> MonthReview:
    counted = await facts(session, user_id, year, month)
    shared = await session.get(SharedMonth, (user_id, year, month))
    return MonthReview(facts=counted, shared_at=shared.shared_at if shared else None)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def share(session: AsyncSession, user_id: str, year: int, month: int, wanted: MonthShare) -> str:
    """The page is a copy of today's facts, so nothing later shows by itself. A new link ends the old one."""
    counted = await facts(session, user_id, year, month)
    if not (counted.tasks_done or counted.milestones or counted.finished):
        raise Problem(409, "month-empty", "There is nothing in this month to show yet")
    now, token = datetime.now(UTC), secrets.token_urlsafe(32)
    page = SharedMonthPage(
        year=year,
        month=month,
        name=wanted.name,
        note=wanted.note,
        tasks=(counted.tasks_done, counted.tasks_planned) if "tasks" in wanted.parts else None,
        milestones=counted.milestones if "milestones" in wanted.parts else None,
        finished=counted.finished if "finished" in wanted.parts else None,
        readiness=counted.readiness if "readiness" in wanted.parts else None,
        shared_at=now,
    )
    row = {"token_hash": _hash(token), "page": page.model_dump(mode="json"), "shared_at": now}
    await session.execute(
        insert(SharedMonth)
        .values(user_id=user_id, year=year, month=month, **row)
        .on_conflict_do_update(index_elements=["user_id", "year", "month"], set_=row)
    )
    return token


async def stop_sharing(session: AsyncSession, user_id: str, year: int, month: int) -> None:
    await session.execute(
        delete(SharedMonth).where(SharedMonth.user_id == user_id, SharedMonth.year == year, SharedMonth.month == month)
    )


async def shared_page(session: AsyncSession, token: str) -> SharedMonthPage:
    page = await session.scalar(select(SharedMonth.page).where(SharedMonth.token_hash == _hash(token)))
    if page is None:
        raise not_found("page")
    return SharedMonthPage.model_validate(page)
