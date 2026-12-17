"""Career goals of the signed-in person."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from masir_api.routes.deps import GoalsReader, GoalsWriter, GoalsWriterHuman, Session
from masir_api.schemas.goal import (
    GoalCreateRequest,
    GoalListResponse,
    GoalResponse,
    GoalUpdateRequest,
    SkillGapResponse,
)
from masir_api.schemas.neighbours import MilestoneOffer, Opportunities, PathComparison
from masir_api.services import goal_service, neighbours, path_service
from masir_api.services.quota_service import plan_for
from masir_api.services.readiness_service import owned_goal

router = APIRouter(prefix="/api/v1/goals", tags=["goals"])


@router.get("")
async def list_goals(who: GoalsReader, session: Session) -> GoalListResponse:
    return await goal_service.list_goals(session, who.sub, await plan_for(who))


@router.post("", status_code=201)
async def create_goal(request: GoalCreateRequest, who: GoalsWriter, session: Session) -> GoalResponse:
    goal = await goal_service.create_goal(session, who.sub, request, await plan_for(who))
    await session.commit()
    return goal_service.goal_response(goal)


@router.get("/milestone-offer")
async def get_milestone_offer(who: GoalsReader) -> MilestoneOffer:
    return MilestoneOffer(url=await neighbours.milestone_offer())


@router.get("/compare")
async def compare_paths(
    who: GoalsReader,
    session: Session,
    role_id: Annotated[list[UUID], Query(min_length=2, max_length=3, description="Repeat for each role")],
    weekly_hours: Annotated[int, Query(ge=1, le=40)] = 8,
) -> PathComparison:
    """Two or three roles side by side for the caller: gaps, study hours and open postings."""
    return await path_service.compare_paths(session, who.sub, role_id, weekly_hours)


@router.get("/{goal_id}")
async def get_goal(goal_id: UUID, who: GoalsReader, session: Session) -> GoalResponse:
    return goal_service.goal_response(await owned_goal(session, goal_id, who.sub))


@router.patch("/{goal_id}")
async def update_goal(goal_id: UUID, request: GoalUpdateRequest, who: GoalsWriter, session: Session) -> GoalResponse:
    plan = await plan_for(who) if request.status == "active" else None
    goal = await goal_service.update_goal(session, goal_id, who.sub, request, plan)
    await session.commit()
    return goal_service.goal_response(goal)


@router.delete("/{goal_id}", status_code=204)
async def delete_goal(goal_id: UUID, who: GoalsWriterHuman, session: Session) -> Response:
    """Removes the goal with its roadmaps and weekly plans."""
    await goal_service.delete_goal(session, goal_id, who.sub)
    await session.commit()
    return Response(status_code=204)


@router.get("/{goal_id}/gaps")
async def get_goal_gaps(goal_id: UUID, who: GoalsReader, session: Session) -> SkillGapResponse:
    return await goal_service.goal_gaps(session, goal_id, who.sub)


@router.get("/{goal_id}/opportunities")
async def get_goal_opportunities(goal_id: UUID, who: GoalsReader, session: Session) -> Opportunities:
    """Openings, tests, mentors and interview practice for this goal in the other Resana products, asked now."""
    return await neighbours.opportunities(session, goal_id, who.sub)
