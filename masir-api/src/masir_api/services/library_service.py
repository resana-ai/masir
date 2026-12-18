"""A person's own books, courses and articles, with their progress and notes."""

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import UUID

from sqlalchemy import delete, false, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.errors import Problem, not_found
from masir_api.models import CourseSearch, LearningResource, LibraryItem
from masir_api.schemas.library import CourseSearchCreate, LibraryItemCreate, LibraryItemUpdate
from masir_api.services.normalizer import has_words, search_words
from masir_api.services.quota_service import lock_person

MAX_ITEMS = 300  # against runaway scripts; no plan sells more
MAX_SEARCHES = 20
State = Literal["new", "reading", "finished"]
Order = Literal["newest", "title", "progress"]


async def library(
    session: AsyncSession,
    user_id: str,
    q: str | None = None,
    state: State | None = None,
    format_: str | None = None,
    sort: Order = "newest",
) -> list[LibraryItem]:
    query = select(LibraryItem).where(LibraryItem.user_id == user_id)
    if q and q.strip():
        found = has_words(q, LibraryItem.title, LibraryItem.author, LibraryItem.notes) if search_words(q) else false()
        query = query.where(found)
    if state:
        low, high = {"new": (0, 0), "reading": (1, 99), "finished": (100, 100)}[state]
        query = query.where(LibraryItem.progress.between(low, high))
    if format_:
        query = query.where(LibraryItem.format == format_)
    orders: dict[str, Any] = {
        "newest": LibraryItem.updated_at.desc(),
        "title": LibraryItem.title,
        "progress": LibraryItem.progress.desc(),
    }
    return list((await session.scalars(query.order_by(orders[sort], LibraryItem.id))).all())


async def course_searches(session: AsyncSession, user_id: str) -> list[CourseSearch]:
    rows = await session.scalars(
        select(CourseSearch).where(CourseSearch.user_id == user_id).order_by(CourseSearch.created_at.desc())
    )
    return list(rows.all())


async def keep_search(session: AsyncSession, user_id: str, request: CourseSearchCreate) -> CourseSearch:
    """The same name again replaces the earlier search."""
    await lock_person(session, user_id)
    kept = await course_searches(session, user_id)
    row = next((one for one in kept if one.name == request.name), None)
    if row is None:
        if len(kept) >= MAX_SEARCHES:
            raise Problem(409, "too-many-searches", f"At most {MAX_SEARCHES} searches are kept", limit=MAX_SEARCHES)
        row = CourseSearch(user_id=user_id, name=request.name)
        session.add(row)
    row.query = request.query
    await session.flush()
    return row


async def forget_search(session: AsyncSession, user_id: str, search_id: UUID) -> None:
    await session.execute(delete(CourseSearch).where(CourseSearch.id == search_id, CourseSearch.user_id == user_id))


async def owned_item(session: AsyncSession, user_id: str, item_id: UUID) -> LibraryItem:
    item = await session.scalar(select(LibraryItem).where(LibraryItem.id == item_id, LibraryItem.user_id == user_id))
    if item is None:
        raise not_found("library-item")
    return item


async def add_item(session: AsyncSession, user_id: str, request: LibraryItemCreate) -> LibraryItem:
    await lock_person(session, user_id)
    count = await session.scalar(select(func.count(LibraryItem.id)).where(LibraryItem.user_id == user_id))
    if (count or 0) >= MAX_ITEMS:
        raise Problem(409, "library-full", f"A library holds at most {MAX_ITEMS} items", limit=MAX_ITEMS)
    item = LibraryItem(user_id=user_id, **request.model_dump())
    session.add(item)
    await session.flush()
    return item


async def start_course(session: AsyncSession, user_id: str, resource_id: UUID) -> LibraryItem:
    """Follow a course of the catalogue in the person's own library. Starting it again changes nothing."""
    course = await session.get(LearningResource, resource_id)
    if course is None:
        raise not_found("resource")
    await lock_person(session, user_id)
    item = await session.scalar(
        select(LibraryItem).where(LibraryItem.user_id == user_id, LibraryItem.resource_id == resource_id)
    )
    if item is None:
        facts = LibraryItemCreate(title=course.title[:255], author=course.teacher, url=None, format=course.format)
        item = await add_item(session, user_id, facts)
        item.url, item.resource_id = course.url, course.id
        await session.flush()
    return item


async def update_item(session: AsyncSession, item: LibraryItem, request: LibraryItemUpdate) -> LibraryItem:
    changes = request.model_dump(exclude_unset=True)
    if changes.get("certificate_url") and changes.get("progress", item.progress) < 100:
        raise Problem(409, "not-finished", "A certificate can be added when the item is finished")
    for name, value in changes.items():
        setattr(item, name, value)
    if item.progress == 100:
        item.finished_at = item.finished_at or datetime.now(UTC)
    else:
        item.finished_at = item.certificate_url = None
    await session.flush()
    return item
