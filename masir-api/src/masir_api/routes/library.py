"""The person's own library. Private: no organisation, member of staff or agent reads it."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from masir_api.routes.deps import GoalsReaderHuman, ResourcesWriter, Session
from masir_api.schemas.course import CourseStart, LinkFacts, LinkRequest
from masir_api.schemas.library import (
    CourseSearchCreate,
    CourseSearchResponse,
    Format,
    LibraryItemCreate,
    LibraryItemResponse,
    LibraryItemUpdate,
)
from masir_api.services import course_link, library_service
from masir_api.services.rate_limit import allow

router = APIRouter(prefix="/api/v1/me/library", tags=["library"])

LINKS_A_MINUTE = 6  # against using Masir to open other people's sites


@router.get("")
async def list_library(
    who: GoalsReaderHuman,
    session: Session,
    q: Annotated[str | None, Query(max_length=120, description="Words of the title, author or notes")] = None,
    state: library_service.State | None = None,
    format: Format | None = None,
    sort: library_service.Order = "newest",
) -> list[LibraryItemResponse]:
    items = await library_service.library(session, who.sub, q, state, format, sort)
    return [LibraryItemResponse.model_validate(item) for item in items]


@router.get("/searches")
async def list_course_searches(who: GoalsReaderHuman, session: Session) -> list[CourseSearchResponse]:
    """Searches of the course page that the person gave a name."""
    return [CourseSearchResponse.model_validate(one) for one in await library_service.course_searches(session, who.sub)]


@router.post("/searches", status_code=201)
async def keep_course_search(
    request: CourseSearchCreate, who: ResourcesWriter, session: Session
) -> CourseSearchResponse:
    row = await library_service.keep_search(session, who.sub, request)
    await session.commit()
    return CourseSearchResponse.model_validate(row)


@router.delete("/searches/{search_id}", status_code=204)
async def forget_course_search(search_id: UUID, who: ResourcesWriter, session: Session) -> Response:
    await library_service.forget_search(session, who.sub, search_id)
    await session.commit()
    return Response(status_code=204)


@router.post("", status_code=201)
async def add_library_item(request: LibraryItemCreate, who: ResourcesWriter, session: Session) -> LibraryItemResponse:
    item = await library_service.add_item(session, who.sub, request)
    await session.commit()
    return LibraryItemResponse.model_validate(item)


@router.post("/start", status_code=201)
async def start_course(request: CourseStart, who: ResourcesWriter, session: Session) -> LibraryItemResponse:
    """Follow a course of the catalogue: its progress, notes and certificate are kept here."""
    item = await library_service.start_course(session, who.sub, request.resource_id)
    await session.commit()
    return LibraryItemResponse.model_validate(item)


@router.post("/read-link")
async def read_link(request: LinkRequest, who: ResourcesWriter, session: Session) -> LinkFacts:
    """What a page says about itself, to fill the form. Nothing is stored; the site's rules are respected."""
    await allow("links", who.sub, LINKS_A_MINUTE, "too-many-links")
    return await course_link.read_link(session, str(request.url))


@router.get("/{item_id}")
async def get_library_item(item_id: UUID, who: GoalsReaderHuman, session: Session) -> LibraryItemResponse:
    return LibraryItemResponse.model_validate(await library_service.owned_item(session, who.sub, item_id))


@router.patch("/{item_id}")
async def update_library_item(
    item_id: UUID, request: LibraryItemUpdate, who: ResourcesWriter, session: Session
) -> LibraryItemResponse:
    item = await library_service.owned_item(session, who.sub, item_id)
    await library_service.update_item(session, item, request)
    await session.commit()
    return LibraryItemResponse.model_validate(item)


@router.delete("/{item_id}", status_code=204)
async def remove_library_item(item_id: UUID, who: ResourcesWriter, session: Session) -> Response:
    await session.delete(await library_service.owned_item(session, who.sub, item_id))
    await session.commit()
    return Response(status_code=204)
