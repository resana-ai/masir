"""Courses inside a milestone: put one in, take one out, or swap it for one that is cheaper, shorter or Persian.

Only rows of the catalogue can be chosen, by the person or for them.
"""

from datetime import date
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from masir_api.errors import Problem, not_found
from masir_api.models import Goal, LearningResource, Milestone, Roadmap, WeeklyPlan, WeeklyTask
from masir_api.schemas.course import CourseOption
from masir_api.schemas.resource import LearningResourceResponse
from masir_api.services.catalog import is_free
from masir_api.services.quota_service import lock_person
from masir_api.services.resource_service import ResourceService

MAX_COURSES = 8


async def _open_milestone(session: AsyncSession, milestone_id: UUID, user_id: str) -> Milestone:
    await lock_person(session, user_id)
    found = (
        await session.execute(
            select(Milestone, Roadmap.status)
            .join(Roadmap)
            .where(Milestone.id == milestone_id, Roadmap.user_id == user_id)
            .with_for_update(of=Milestone)
        )
    ).one_or_none()
    if found is None:
        raise not_found("milestone")
    milestone, roadmap_status = found
    if milestone.status in {"completed", "skipped"} or roadmap_status not in {"draft", "active"}:
        raise Problem(409, "milestone-closed", "The courses of a finished step stay as they were")
    return milestone


def _toman(course: LearningResourceResponse) -> int | None:
    """Prices are compared only where both are known in the same money; free is free in any."""
    return 0 if course.is_free else course.price_toman


def _minutes(course: LearningResourceResponse) -> int | None:
    return course.duration_minutes or (course.duration_hours * 60 if course.duration_hours else None)


async def options(
    session: AsyncSession, milestone_id: UUID, user_id: str, *, instead_of: UUID | None, first_language: str, every: bool = False
) -> list[CourseOption]:
    """``every``: also those that do not fit how the person likes to learn, as the goal says."""
    row = (
        await session.execute(
            select(Milestone, Goal.learning)
            .join(Roadmap, Milestone.roadmap_id == Roadmap.id)
            .join(Goal, Roadmap.goal_id == Goal.id)
            .where(Milestone.id == milestone_id, Roadmap.user_id == user_id)
        )
    ).one_or_none()
    if row is None:
        raise not_found("milestone")
    milestone, likes = row[0], {} if every else row[1] or {}
    language = likes.get("language")
    service = ResourceService(session)
    present = {UUID(str(item["resource_id"])) for item in milestone.learning_resources}
    now = await service.get_resource_by_id(instead_of) if instead_of in present and instead_of else None
    skills = [UUID(skill) for skill in milestone.skill_ids]
    if now and (shared := [skill for skill in skills if skill in now.skill_ids]):
        skills = shared
    found, _ = await service.list_resources(
        skill_ids=skills,
        first_language=language or first_language,
        languages=[language, "mixed"] if language else None,
        formats=likes.get("formats"),
        max_price=likes.get("max_price"),
        page_size=60,
    )
    price, minutes = (_toman(now), _minutes(now)) if now else (None, None)
    return [
        CourseOption(
            course=course,
            cheaper=price is not None and (theirs := _toman(course)) is not None and theirs < price,
            shorter=minutes is not None and (length := _minutes(course)) is not None and length < minutes,
            persian=course.language == "fa" and now is not None and now.language != "fa",
        )
        for course in found
        if course.id not in present
    ]


async def choose(
    session: AsyncSession, milestone_id: UUID, user_id: str, resource_id: UUID, instead_of: UUID | None
) -> Milestone:
    milestone = await _open_milestone(session, milestone_id, user_id)
    row = await session.get(LearningResource, resource_id)
    if row is None or row.status != "active":
        raise not_found("resource")
    entries = list(milestone.learning_resources)
    ids = [UUID(str(item["resource_id"])) for item in entries]
    if resource_id in ids:
        return milestone
    if instead_of is not None and instead_of not in ids:
        raise not_found("resource")
    entry = {
        "resource_id": str(row.id),
        "title": row.title,
        "url": row.url,
        "language": row.language,
        "resource_type": row.format,
        "priority": entries[ids.index(instead_of)].get("priority", 1) if instead_of else 2,
        "estimated_hours": row.duration_hours,
        "is_free": is_free(row),
    }
    if instead_of is not None:
        entries[ids.index(instead_of)] = entry
        await _leave_weeks(session, milestone_id, instead_of, row)
    elif len(entries) >= MAX_COURSES:
        raise Problem(409, "too-many-courses", f"A step holds at most {MAX_COURSES} courses", limit=MAX_COURSES)
    else:
        entries.append(entry)
    milestone.learning_resources = entries
    flag_modified(milestone, "learning_resources")
    return milestone


async def take_out(session: AsyncSession, milestone_id: UUID, user_id: str, resource_id: UUID) -> Milestone:
    milestone = await _open_milestone(session, milestone_id, user_id)
    left = [item for item in milestone.learning_resources if str(item["resource_id"]) != str(resource_id)]
    if len(left) == len(milestone.learning_resources):
        raise not_found("resource")
    milestone.learning_resources = left
    await _leave_weeks(session, milestone_id, resource_id, None)
    return milestone


async def _leave_weeks(session: AsyncSession, milestone_id: UUID, old: UUID, new: LearningResource | None) -> None:
    """Open tasks of this and later weeks follow the change; what was done stays as it was."""
    weeks = select(WeeklyPlan.id).where(WeeklyPlan.end_date >= date.today())
    mine = (
        WeeklyTask.milestone_id == milestone_id,
        WeeklyTask.resource_id == old,
        WeeklyTask.status == "pending",
        WeeklyTask.is_own.is_(False),
        WeeklyTask.weekly_plan_id.in_(weeks),
    )
    if new is None:
        await session.execute(delete(WeeklyTask).where(*mine).execution_options(synchronize_session=False))
        return
    for task in (await session.scalars(select(WeeklyTask).where(*mine))).all():
        task.resource_id, task.title = new.id, new.title[:255]
