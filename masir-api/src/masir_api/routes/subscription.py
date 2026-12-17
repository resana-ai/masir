"""The plan that applies now. Plans are bought in Resana Core, not here."""

from fastapi import APIRouter

from masir_api.routes.deps import GoalsReader, Session
from masir_api.schemas.subscription import SubscriptionResponse, UserQuotaStatusResponse
from masir_api.services.quota_service import plan_for, quota_status

router = APIRouter(prefix="/api/v1/me", tags=["subscription"])


@router.get("/subscription")
async def get_my_plan(who: GoalsReader) -> SubscriptionResponse:
    plan = await plan_for(who)
    return SubscriptionResponse(
        plan_id=plan.id,
        plan_name=plan.name,
        source="organization" if plan.org_id else "default",
        org_id=plan.org_id,
        limits=dict(plan.limits),
    )


@router.get("/quota")
async def get_my_quota(who: GoalsReader, session: Session) -> UserQuotaStatusResponse:
    return await quota_status(session, who.sub, await plan_for(who))
