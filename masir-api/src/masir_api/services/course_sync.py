"""Fills the catalogue from the sites staff switched on: slowly, politely and only for skills our roles need.

One reading of a source runs at a time, also with several workers (a lease in its row). A price or rating always
comes with the time it was read. A course the site no longer lists is not offered any more.
"""

import logging
import math
import os
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.database import session_scope
from masir_api.errors import Problem, not_found
from masir_api.models import (
    CourseSource,
    Exercise,
    ExerciseSkill,
    LearningResource,
    ResourceProvider,
    ResourceSkillTag,
    Skill,
)
from masir_api.schemas.course import SourceState
from masir_api.sources import base
from masir_api.sources.base import Course, Matcher, Source, Visit
from masir_api.sources.faradars import Faradars
from masir_api.sources.http import Reader, Refused
from masir_api.sources.maktabkhooneh import Maktabkhooneh
from masir_api.sources.microsoft import Microsoft
from masir_api.sources.quera import Quera
from masir_api.sources.words import TOPICS

logger = logging.getLogger(__name__)

_ALL: tuple[Source, ...] = (Maktabkhooneh(), Quera(), Microsoft(), Faradars())
SOURCES: Mapping[str, Source] = {source.key: source for source in _ALL}
# Sites Masir must not read. Named so that nobody wonders why they are missing.
CLOSED = {"coursera": ("کورسرا", "Coursera", "https://www.coursera.org")}
EVERY = timedelta(days=1)
RETRY = timedelta(hours=1)
REST = timedelta(days=7)  # between two looks at a source that stopped
LEASE = timedelta(hours=2)
STOP = {"gone", "robots", "format"}  # the site changed; asking again in an hour does not help


def pages_a_day() -> int:
    """Single course pages opened in one reading, one a second at most."""
    return max(0, int(os.environ.get("MASIR_COURSE_PAGES", "400")))


async def states(session: AsyncSession) -> list[SourceState]:
    rows = {row.key: row for row in (await session.scalars(select(CourseSource))).all()}
    counts = dict(
        (
            await session.execute(
                select(LearningResource.source, func.count())
                .where(LearningResource.source.is_not(None), LearningResource.status == "active")
                .group_by(LearningResource.source)
            )
        )
        .all()
    )
    exercises = dict((await session.execute(select(Exercise.source, func.count()).group_by(Exercise.source))).all())
    found = [
        SourceState(
            key=key,
            name_fa=source.names[0],
            name_en=source.names[1],
            website=source.website,
            allowed=True,
            enabled=bool(row and row.enabled),
            status=row.status if row else "never",
            error=row.error if row else None,
            last_success=row.last_success if row else None,
            last_try=row.last_try if row else None,
            next_at=row.next_at if row and row.enabled else None,
            courses=counts.get(key, 0),
            exercises=exercises.get(key, 0),
        )
        for key, source in SOURCES.items()
        for row in (rows.get(key),)
    ]
    return found + [
        SourceState(key=key, name_fa=fa, name_en=en, website=website, allowed=False, enabled=False, status="closed")
        for key, (fa, en, website) in CLOSED.items()
    ]


async def switch(session: AsyncSession, key: str, enabled: bool) -> None:
    """Staff turn a source on or off. Rows already read stay, with their date."""
    if key in CLOSED:
        raise Problem(409, "source-closed", "The terms of this site do not allow Masir to read it")
    if key not in SOURCES:
        raise not_found("source")
    now = datetime.now(UTC)
    await session.execute(
        insert(CourseSource)
        .values(key=key, enabled=enabled, status="never", failures=0, found=0, next_at=now)
        .on_conflict_do_update(index_elements=["key"], set_={"enabled": enabled, "next_at": now})
    )


async def _claim() -> str | None:
    """The next source that is due, held for this process."""
    now = datetime.now(UTC)
    async with session_scope() as session:
        row = await session.scalar(
            select(CourseSource)
            .where(
                CourseSource.enabled,
                CourseSource.key.in_(SOURCES),
                or_(CourseSource.next_at.is_(None), CourseSource.next_at <= now),
                or_(CourseSource.lease_until.is_(None), CourseSource.lease_until < now),
            )
            .order_by(CourseSource.next_at.nulls_first())
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if row is None:
            return None
        row.lease_until, row.last_try = now + LEASE, now
        await session.commit()
        return row.key


async def sync_due(make_reader: Callable[[], Reader] = Reader) -> str | None:
    """Read one source that is due. ``None`` when none is."""
    key = await _claim()
    if key is None:
        return None
    reader = make_reader()
    values: dict[str, Any]
    now = datetime.now(UTC)
    try:
        visit = await _read(SOURCES[key], reader)
        done = datetime.now(UTC)
        values = {"status": "ok" if visit.whole else "partial", "error": None, "failures": 0, "last_success": done}
        values["next_at"] = done + EVERY
        if visit.whole:
            values |= {"last_whole": done, "etag": _short(visit.etag, 300), "modified": _short(visit.modified, 100)}
            if visit.unchanged:
                values.pop("last_whole")
    except Refused as refused:
        logger.warning("course source %s: %s", key, refused)
        failures = CourseSource.failures + 1
        stopped = refused.code in STOP
        values = {
            "status": "stopped" if stopped else "failed",
            "error": f"{refused.code}: {refused}"[:300],
            "failures": failures,
            "next_at": now + (REST if stopped else RETRY),
        }
    except Exception as exc:
        logger.exception("course source %s failed", key)
        values = {"status": "failed", "error": type(exc).__name__, "failures": CourseSource.failures + 1, "next_at": now + EVERY}
    finally:
        await reader.aclose()
    async with session_scope() as session:
        values["found"] = (
            select(func.count())
            .select_from(LearningResource)
            .where(LearningResource.source == key, LearningResource.status == "active")
            .scalar_subquery()
        )
        await session.execute(update(CourseSource).where(CourseSource.key == key).values(lease_until=None, **values))
        await session.commit()
    return key


def _short(value: str | None, limit: int) -> str | None:
    return value if value and len(value) <= limit else None


async def _still_on(key: str) -> bool:
    async with session_scope() as session:
        return bool(await session.scalar(select(CourseSource.enabled).where(CourseSource.key == key)))


async def _read(source: Source, reader: Reader) -> Visit:
    async with session_scope() as session:
        matcher = Matcher((await session.scalars(select(Skill))).all())
        rows = await session.execute(
            select(LearningResource.url, LearningResource.last_checked).where(LearningResource.source == source.key)
        )
        known = {url: checked for url, checked in rows if checked}
        state = await session.get_one(CourseSource, source.key)
        # once a week the whole list is asked for again, so that old prices are renewed
        recent = state.last_whole is not None and state.last_whole > datetime.now(UTC) - REST
        provider = await _provider(session, source)
        await session.commit()
    visit = Visit(reader, matcher, known, pages_a_day())
    if recent:
        visit.etag, visit.modified = state.etag, state.modified
    async for course in source.courses(visit):
        skills = matcher.find(f"{course.title} . {course.about}")
        if skills:
            await _store(source.key, provider, course, skills)
        if not await _still_on(source.key):  # the stop switch works in the middle of a reading too
            visit.whole = False
            return visit
    async for exercise in source.exercises(visit):
        await _store_exercise(source.key, exercise, matcher)
    if visit.listed and not visit.unchanged:
        await _drop_missing(source.key, visit.listed)
    return visit


async def _provider(session: AsyncSession, source: Source) -> UUID:
    name_fa, name_en = source.names
    row = await session.scalar(select(ResourceProvider).where(ResourceProvider.name.in_([name_fa, name_en])).limit(1))
    if row is None:
        row = ResourceProvider(name=name_fa, website_url=source.website, affiliate_program=False)
        session.add(row)
    row.name_en = name_en
    await session.flush()
    return row.id


async def _store(key: str, provider: UUID, course: Course, skills: list[UUID]) -> None:
    async with session_scope() as session:
        row = await session.scalar(
            select(LearningResource)
            .where(
                or_(
                    LearningResource.url == course.url,
                    (LearningResource.source == key) & (LearningResource.external_id == course.external_id),
                )
            )
            .order_by(LearningResource.source.is_(None))
            .options(selectinload(LearningResource.skill_tags))
            .limit(1)
            .with_for_update(of=LearningResource)
        )
        if row is None:
            row = LearningResource(provider_id=provider, access_label="unchecked", is_affiliate=False, skill_tags=[])
            session.add(row)
        row.source, row.external_id = key, course.external_id
        row.title, row.url, row.language, row.format = course.title, course.url[:1000], course.language, course.format
        row.teacher, row.level = course.teacher, course.level or row.level
        row.duration_minutes = course.minutes
        row.duration_hours = math.ceil(course.minutes / 60) if course.minutes else None
        row.price_toman, row.price_usd = course.price_toman, course.price_usd
        row.source_rating, row.source_ratings_count = course.rating, course.ratings
        row.last_checked = datetime.now(UTC)
        if row.status == "gone":
            row.status = "active"
        have = {tag.skill_id for tag in row.skill_tags}
        row.skill_tags += [ResourceSkillTag(skill_id=skill, relevance_score=1.0) for skill in skills if skill not in have]
        await session.commit()


async def _store_exercise(key: str, exercise: base.Exercise, matcher: Matcher) -> None:
    skills = matcher.find(" . ".join(TOPICS[exercise.topic]))
    async with session_scope() as session:
        row = await session.scalar(
            select(Exercise).where(Exercise.source == key, Exercise.external_id == exercise.external_id).with_for_update()
        )
        if row is None:
            row = Exercise(source=key, external_id=exercise.external_id, topics=[], skill_tags=[])
            session.add(row)
        row.title, row.url, row.level = exercise.title, exercise.url, exercise.level
        row.solved, row.tried, row.read_at = exercise.solved, exercise.tried, datetime.now(UTC)
        row.topics = sorted({*row.topics, exercise.topic})
        have = {tag.skill_id for tag in row.skill_tags}
        row.skill_tags += [ExerciseSkill(skill_id=skill) for skill in skills if skill not in have]
        await session.commit()


async def _drop_missing(key: str, listed: set[str]) -> None:
    """Courses the site took away are no longer offered. A list that suddenly lost half of them is not believed."""
    async with session_scope() as session:
        rows = await session.execute(
            select(LearningResource.id, LearningResource.url).where(
                LearningResource.source == key, LearningResource.status == "active"
            )
        )
        stored = dict(rows.all())
        missing = [id_ for id_, url in stored.items() if url not in listed]
        if not missing or len(missing) * 2 > len(stored):
            return
        await session.execute(update(LearningResource).where(LearningResource.id.in_(missing)).values(status="gone"))
        await session.commit()
