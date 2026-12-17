"""Cohorts of an organisation. Core decides who is an admin; the member decides what is shared."""

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Response

from masir_api.routes.deps import GoalsReaderHuman, OrgReader, Session, SettingsWriter
from masir_api.schemas.org import (
    CohortAnalyticsResponse,
    CohortCreated,
    CohortCreateRequest,
    CohortJoinRequest,
    CohortMemberProgress,
    CohortSummary,
    MyCohort,
    SharingUpdate,
)
from masir_api.services import cohort_service as service
from masir_api.services.outbox import record
from masir_api.services.rate_limit import SLOW, allow
from masir_api.workers.relay import send_withdrawals

router = APIRouter(prefix="/api/v1", tags=["organizations"])


@router.get("/org/cohorts")
async def list_cohorts(who: OrgReader, session: Session) -> list[CohortSummary]:
    return await service.list_cohorts(session, await service.require_org_admin(who))


@router.post("/org/cohorts", status_code=201)
async def create_cohort(request: CohortCreateRequest, who: SettingsWriter, session: Session) -> CohortCreated:
    org_id = await service.require_org_admin(who)
    cohort, code = await service.create_cohort(session, org_id, who.sub, request)
    result = CohortCreated(**(await service.summary(session, cohort)).model_dump(), join_code=code)
    record(session, who.sub, "cohort.created", str(cohort.id), org_id=org_id)
    await session.commit()
    return result


@router.post("/org/cohorts/{cohort_id}/close")
async def close_cohort(cohort_id: UUID, who: SettingsWriter, session: Session) -> CohortSummary:
    """Nobody can join any more. Members keep their membership and can leave."""
    org_id = await service.require_org_admin(who)
    cohort = await service.org_cohort(session, cohort_id, org_id)
    cohort.status = "closed"
    result = await service.summary(session, cohort)
    record(session, who.sub, "cohort.closed", str(cohort.id), org_id=org_id)
    await session.commit()
    return result


@router.get("/org/cohorts/{cohort_id}/analytics")
async def get_cohort_analytics(cohort_id: UUID, who: OrgReader, session: Session) -> CohortAnalyticsResponse:
    """Totals only, and only from ten members up."""
    org_id = await service.require_org_admin(who)
    return await service.analytics(session, await service.org_cohort(session, cohort_id, org_id))


@router.get("/org/cohorts/{cohort_id}/members")
async def list_sharing_members(cohort_id: UUID, who: OrgReader, session: Session, response: Response) -> list[CohortMemberProgress]:
    """Only the members who share their own progress."""
    org_id = await service.require_org_admin(who)
    response.headers["Cache-Control"]="private, no-store"
    members = await service.sharing_members(session, await service.org_cohort(session, cohort_id, org_id))
    record(session, who.sub, "cohort.members_viewed", str(cohort_id), org_id=org_id)
    await session.commit()
    return members


@router.post("/org/join")
async def join_cohort(request: CohortJoinRequest, who: SettingsWriter, session: Session) -> MyCohort:
    await allow("codes", who.sub, SLOW)
    member = await service.join(session, who, request.code, request.share_level)
    await session.commit()
    _, cohort = await service.membership(session, member.cohort_id, who.sub)
    return await service.my_cohort(session, member, cohort)


@router.get("/me/cohorts")
async def list_my_cohorts(who: GoalsReaderHuman, session: Session) -> list[MyCohort]:
    return await service.my_cohorts(session, who.sub)


@router.get("/me/cohorts/{cohort_id}/sharing-preview")
async def preview_sharing(cohort_id: UUID, who: GoalsReaderHuman, session: Session, response: Response) -> CohortMemberProgress:
    """Review your own progress as it would appear to this cohort's administrators."""
    response.headers["Cache-Control"]="private, no-store"
    return await service.sharing_preview(session, cohort_id, who.sub)


@router.patch("/me/cohorts/{cohort_id}")
async def change_sharing(
    cohort_id: UUID, request: SharingUpdate, who: SettingsWriter, session: Session, tasks: BackgroundTasks
) -> MyCohort:
    """Takes effect at once: the organisation stops or starts seeing this person's own progress."""
    member, cohort = await service.membership(session, cohort_id, who.sub)
    prior = member.grant_id
    await service.set_sharing(session, member, cohort, request.share_level)
    await session.commit()
    if prior and request.share_level == "aggregate_only":
        tasks.add_task(send_withdrawals, prior)
    return await service.my_cohort(session, member, cohort)


@router.delete("/me/cohorts/{cohort_id}", status_code=204)
async def leave_cohort(cohort_id: UUID, who: SettingsWriter, session: Session, tasks: BackgroundTasks) -> Response:
    member, cohort = await service.membership(session, cohort_id, who.sub)
    prior = member.grant_id
    await service.set_sharing(session, member, cohort, "aggregate_only")
    await session.delete(member)
    await session.commit()
    if prior:
        tasks.add_task(send_withdrawals, prior)
    return Response(status_code=204)
