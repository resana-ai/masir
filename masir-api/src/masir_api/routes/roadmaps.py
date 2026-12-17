"""Roadmaps. An agent can ask for a draft; only the person activates it or completes a milestone."""

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks

from masir_api.routes.deps import GoalsReader, GoalsWriter, GoalsWriterHuman, Session
from masir_api.schemas.roadmap import (
    JobStatusResponse,
    MilestoneCompleteRequest,
    MilestoneResponse,
    MilestoneSwapRequest,
    MilestoneUpdate,
    PracticeProjectResponse,
    PrerequisiteValidationResponse,
    ProjectWork,
    RoadmapCreateRequest,
    RoadmapJobResponse,
    RoadmapResponse,
)
from masir_api.services import roadmap_service as service
from masir_api.services.quota_service import plan_for
from masir_api.services.rate_limit import ORGANISATION_ROADMAPS, SLOW, allow

router = APIRouter(prefix="/api/v1", tags=["roadmaps"])


@router.post("/roadmaps", status_code=202)
async def create_roadmap(
    request: RoadmapCreateRequest, who: GoalsWriter, session: Session, background: BackgroundTasks
) -> RoadmapJobResponse:
    """Queues a draft. Follow ``/jobs/{job_id}`` until ``result_id`` is there."""
    plan = await plan_for(who)
    await allow("roadmaps", who.sub, SLOW)
    if plan.org_id:
        await allow("organisation-roadmaps", plan.org_id, ORGANISATION_ROADMAPS)
    job = await service.request_roadmap(session, who.sub, request, plan)
    await session.commit()
    background.add_task(service.run_job, job.id)
    return RoadmapJobResponse(job_id=job.id, status="queued", message=service.JOB_MESSAGES[job.status])


@router.get("/jobs/{job_id}")
async def get_job(job_id: UUID, who: GoalsReader, session: Session) -> JobStatusResponse:
    return service.job_response(await service.owned_job(session, job_id, who.sub))


@router.post("/jobs/{job_id}/cancel")
async def cancel_job(job_id: UUID, who: GoalsWriter, session: Session) -> JobStatusResponse:
    """Stop making a roadmap. A job that has already finished stays as it is."""
    job = await service.cancel_job(session, job_id, who.sub)
    await session.commit()
    return service.job_response(job)


@router.get("/roadmaps")
async def list_roadmaps(who: GoalsReader, session: Session, goal_id: UUID | None = None) -> list[RoadmapResponse]:
    return [service.roadmap_response(r) for r in await service.list_roadmaps(session, who.sub, goal_id)]


@router.get("/roadmaps/{roadmap_id}")
async def get_roadmap(roadmap_id: UUID, who: GoalsReader, session: Session) -> RoadmapResponse:
    return service.roadmap_response(await service.owned_roadmap(session, roadmap_id, who.sub))


@router.post("/roadmaps/{roadmap_id}/activate")
async def activate_roadmap(roadmap_id: UUID, who: GoalsWriterHuman, session: Session) -> RoadmapResponse:
    """Start following a draft. The roadmap followed before it is archived."""
    roadmap = await service.activate(session, roadmap_id, who.sub)
    await session.commit()
    return service.roadmap_response(roadmap)


@router.put("/roadmaps/{roadmap_id}/milestones/{milestone_id}")
async def update_milestone(
    roadmap_id: UUID, milestone_id: UUID, change: MilestoneUpdate, who: GoalsWriterHuman, session: Session
) -> MilestoneResponse:
    milestone = await service.update_milestone(session, roadmap_id, milestone_id, who.sub, change)
    await session.commit()
    return MilestoneResponse.model_validate(milestone)


@router.put("/practice-projects/{project_id}")
async def save_project(
    project_id: UUID, work: ProjectWork, who: GoalsWriterHuman, session: Session
) -> PracticeProjectResponse:
    """Finished steps, the person's own check and the link to the result."""
    project = await service.save_project(session, project_id, who.sub, work)
    await session.commit()
    return PracticeProjectResponse.model_validate(project)


@router.post("/roadmaps/{roadmap_id}/milestones/swap")
async def swap_milestones(
    roadmap_id: UUID, swap: MilestoneSwapRequest, who: GoalsWriterHuman, session: Session
) -> PrerequisiteValidationResponse:
    result = await service.swap_milestones(session, roadmap_id, who.sub, swap)
    await session.commit()
    return result


@router.post("/roadmaps/{roadmap_id}/milestones/{milestone_id}/complete")
async def complete_milestone(
    roadmap_id: UUID, milestone_id: UUID, request: MilestoneCompleteRequest, who: GoalsWriterHuman, session: Session
) -> MilestoneResponse:
    """The person's own statement, with an optional link to what they made."""
    link = str(request.project_url) if request.project_url else None
    milestone = await service.complete_milestone(session, roadmap_id, milestone_id, who.sub, link)
    await session.commit()
    return MilestoneResponse.model_validate(milestone)
