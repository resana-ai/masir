"""A plan that follows real life. Only the person decides: an agent gets 403."""

from uuid import UUID

from fastapi import APIRouter

from masir_api.routes.deps import GoalsReaderHuman, GoalsWriterHuman, Session
from masir_api.schemas.adapt import CalendarCheckRequest, CalendarWeek, PlanChangeDecision, PlanChangeResponse
from masir_api.services import adapt_service

router = APIRouter(prefix="/api/v1", tags=["weekly"])


@router.get("/goals/{goal_id}/plan-changes")
async def list_plan_changes(goal_id: UUID, who: GoalsReaderHuman, session: Session) -> list[PlanChangeResponse]:
    """Suggestions for missed weeks and public holidays are looked up now; calendar ones stay from the last check."""
    found = await adapt_service.changes(session, goal_id, who.sub)
    answer = [PlanChangeResponse.model_validate(change) for change in found]
    await session.commit()
    return answer


@router.post("/goals/{goal_id}/plan-changes/calendar")
async def check_calendar(
    goal_id: UUID, request: CalendarCheckRequest, who: GoalsWriterHuman, session: Session
) -> list[CalendarWeek]:
    """The hours a calendar leaves in the next eight weeks. The file is not stored."""
    weeks = await adapt_service.check_calendar(session, goal_id, who.sub, request)
    await session.commit()
    return weeks


@router.post("/plan-changes/{change_id}/decision")
async def decide_plan_change(
    change_id: UUID, request: PlanChangeDecision, who: GoalsWriterHuman, session: Session
) -> PlanChangeResponse:
    change = await adapt_service.decide(session, change_id, who.sub, accept=request.accept)
    answer = PlanChangeResponse.model_validate(change)
    await session.commit()
    return answer
