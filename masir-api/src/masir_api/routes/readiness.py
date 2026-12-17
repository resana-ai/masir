"""How much of a role's requirements the person covers. It is never a chance of being hired."""

from uuid import UUID

from fastapi import APIRouter

from masir_api.routes.deps import GoalsReader, Session
from masir_api.schemas.readiness import HistoricalReadinessPoint, ReadinessReportResponse
from masir_api.services.readiness_service import current_goal_id, history, owned_goal, readiness_report

router = APIRouter(prefix="/api/v1", tags=["readiness"])


@router.get("/goals/{goal_id}/readiness")
async def get_goal_readiness(goal_id: UUID, who: GoalsReader, session: Session) -> ReadinessReportResponse:
    return await readiness_report(session, goal_id, who.sub)


@router.get("/goals/{goal_id}/readiness/history")
async def get_goal_readiness_history(
    goal_id: UUID, who: GoalsReader, session: Session
) -> list[HistoricalReadinessPoint]:
    await owned_goal(session, goal_id, who.sub)
    return await history(session, goal_id)


@router.get("/me/readiness")
async def get_my_readiness(who: GoalsReader, session: Session, goal_id: UUID | None = None) -> ReadinessReportResponse:
    """The given goal, or the latest active one."""
    return await readiness_report(session, await current_goal_id(session, who.sub, goal_id), who.sub)
