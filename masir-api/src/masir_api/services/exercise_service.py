"""Practice exercises of other sites, and the ones a person chose for a milestone."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import false, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.errors import Problem, not_found
from masir_api.models import Exercise, ExerciseSkill, Milestone, MilestoneExercise, Roadmap
from masir_api.schemas.course import ExerciseLevel, ExerciseList, ExerciseResponse, PracticeResponse
from masir_api.services.normalizer import search_words

MAX_PRACTICE = 20


def response(row: Exercise) -> ExerciseResponse:
    return ExerciseResponse(
        id=row.id,
        source=row.source,
        title=row.title,
        url=row.url,
        level=row.level,
        topics=row.topics,
        solved=row.solved,
        tried=row.tried,
        read_at=row.read_at,
        skill_ids=[tag.skill_id for tag in row.skill_tags],
    )


async def find(
    session: AsyncSession,
    *,
    q: str | None = None,
    skill_ids: list[UUID] | None = None,
    topic: str | None = None,
    level: ExerciseLevel | None = None,
    page: int = 1,
    page_size: int = 20,
) -> ExerciseList:
    """Most solved first, which for an open bank means the ones people can start with."""
    query = select(Exercise)
    for word in search_words(q or ""):
        query = query.where(Exercise.search_text.contains(word, autoescape=True))
    if q and q.strip() and not search_words(q):  # signs only
        query = query.where(false())
    if skill_ids is not None:
        query = query.where(Exercise.skill_tags.any(ExerciseSkill.skill_id.in_(skill_ids)))
    if topic:
        query = query.where(Exercise.topics.contains([topic]))
    if level:
        query = query.where(Exercise.level == level)
    total = await session.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = await session.scalars(
        query.order_by(Exercise.solved.desc().nulls_last(), Exercise.title, Exercise.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return ExerciseList(exercises=[response(row) for row in rows.all()], total=total, page=page, page_size=page_size)


async def owned_milestone(session: AsyncSession, milestone_id: UUID, user_id: str) -> Milestone:
    row = await session.scalar(
        select(Milestone).join(Roadmap).where(Milestone.id == milestone_id, Roadmap.user_id == user_id)
    )
    if row is None:
        raise not_found("milestone")
    return row


async def practice(session: AsyncSession, milestone_id: UUID, user_id: str) -> list[PracticeResponse]:
    await owned_milestone(session, milestone_id, user_id)
    rows = await session.scalars(
        select(MilestoneExercise)
        .where(MilestoneExercise.milestone_id == milestone_id)
        .order_by(MilestoneExercise.added_at, MilestoneExercise.exercise_id)
    )
    return [_practice(row) for row in rows.all()]


def _practice(row: MilestoneExercise) -> PracticeResponse:
    return PracticeResponse(exercise=response(row.exercise), added_at=row.added_at, done_at=row.done_at)


async def add(session: AsyncSession, milestone_id: UUID, exercise_id: UUID, user_id: str) -> None:
    await owned_milestone(session, milestone_id, user_id)
    if await session.get(Exercise, exercise_id) is None:
        raise not_found("exercise")
    if await session.get(MilestoneExercise, (milestone_id, exercise_id)):
        return
    count = await session.scalar(
        select(func.count()).select_from(MilestoneExercise).where(MilestoneExercise.milestone_id == milestone_id)
    )
    if (count or 0) >= MAX_PRACTICE:
        raise Problem(409, "too-many-exercises", f"A milestone holds at most {MAX_PRACTICE} exercises", limit=MAX_PRACTICE)
    session.add(MilestoneExercise(milestone_id=milestone_id, exercise_id=exercise_id, user_id=user_id))


async def _chosen(session: AsyncSession, milestone_id: UUID, exercise_id: UUID, user_id: str) -> MilestoneExercise:
    await owned_milestone(session, milestone_id, user_id)
    row = await session.get(MilestoneExercise, (milestone_id, exercise_id))
    if row is None:
        raise not_found("exercise")
    return row


async def mark(session: AsyncSession, milestone_id: UUID, exercise_id: UUID, user_id: str, done: bool) -> None:
    row = await _chosen(session, milestone_id, exercise_id, user_id)
    row.done_at = (row.done_at or datetime.now(UTC)) if done else None


async def remove(session: AsyncSession, milestone_id: UUID, exercise_id: UUID, user_id: str) -> None:
    await session.delete(await _chosen(session, milestone_id, exercise_id, user_id))
