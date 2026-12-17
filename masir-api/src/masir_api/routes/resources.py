"""The catalogue of learning resources (public) and what the person does with it."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query

from masir_api.routes.deps import GoalsReader, ResourcesWriter, Session
from masir_api.schemas.resource import (
    LearningResourceDetailResponse,
    LearningResourceResponse,
    ResourceActionResponse,
    ResourceListResponse,
    ResourceRateRequest,
    ResourceReportBrokenRequest,
    ResourceSaveRequest,
)
from masir_api.services.quota_service import plan_for
from masir_api.services.resource_service import ResourceService, Sort

router = APIRouter(prefix="/api/v1", tags=["resources"])


@router.get("/resources")
async def list_resources(
    session: Session,
    q: Annotated[str | None, Query(max_length=120, description="Words of the title, the teacher or a skill")] = None,
    skill_id: UUID | None = None,
    source: Annotated[str | None, Query(max_length=40)] = None,
    language: Literal["fa", "en", "mixed"] | None = None,
    format_type: Annotated[Literal["video", "text", "interactive", "book"] | None, Query(alias="format")] = None,
    level: Literal["beginner", "intermediate", "advanced"] | None = None,
    access_label: Literal["direct", "limited", "fx_payment", "unchecked"] | None = None,
    free_only: bool = False,
    max_price: Annotated[int | None, Query(ge=0, description="Toman; courses without a known price are left out")] = None,
    max_hours: Annotated[int | None, Query(ge=1, le=1000)] = None,
    min_rating: Annotated[float | None, Query(ge=1, le=5)] = None,
    non_affiliate_only: bool = False,
    first_language: Annotated[Literal["fa", "en"], Query(description="Resources in this language come first")] = "fa",
    sort: Sort = "best",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ResourceListResponse:
    items, total = await ResourceService(session).list_resources(
        skill_ids=[skill_id] if skill_id else None,
        q=q,
        source=source,
        language=language,
        format_type=format_type,
        level=level,
        access_label=access_label,
        free_only=free_only,
        max_price=max_price,
        max_hours=max_hours,
        min_rating=min_rating,
        non_affiliate_only=non_affiliate_only,
        first_language=first_language,
        sort=sort,
        page=page,
        page_size=page_size,
    )
    return ResourceListResponse(resources=items, total=total, page=page, page_size=page_size)


@router.get("/resources/compare")
async def compare_resources(
    session: Session, ids: Annotated[list[UUID], Query(description="Two or three courses", max_length=3)]
) -> list[LearningResourceResponse]:
    return await ResourceService(session).compare(ids)


@router.get("/me/resources")
async def list_saved_resources(who: GoalsReader, session: Session) -> list[LearningResourceResponse]:
    return await ResourceService(session).saved(who.sub)


@router.get("/resources/{resource_id}")
async def get_resource(resource_id: UUID, session: Session) -> LearningResourceDetailResponse:
    return await ResourceService(session).get_resource_by_id(resource_id)


@router.get("/resources/{resource_id}/alternatives")
async def get_alternatives(resource_id: UUID, session: Session) -> list[LearningResourceResponse]:
    return await ResourceService(session).alternatives(resource_id)


@router.post("/resources/{resource_id}/report-broken")
async def report_broken_resource(
    resource_id: UUID, request: ResourceReportBrokenRequest, who: ResourcesWriter, session: Session
) -> ResourceActionResponse:
    return await ResourceService(session).report_broken_resource(who.sub, resource_id, request.reason)


@router.post("/resources/{resource_id}/save")
async def save_resource(
    resource_id: UUID, request: ResourceSaveRequest, who: ResourcesWriter, session: Session
) -> ResourceActionResponse:
    return await ResourceService(session).save_resource(who.sub, resource_id, request.is_saved, await plan_for(who))


@router.post("/resources/{resource_id}/rate")
async def rate_resource(
    resource_id: UUID, request: ResourceRateRequest, who: ResourcesWriter, session: Session
) -> ResourceActionResponse:
    return await ResourceService(session).rate_resource(who.sub, resource_id, request.rating)
