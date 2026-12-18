"""Plans come from Resana Core; Masir counts the use.

``active_roadmaps`` is the plan limit Core holds. The monthly caps below are Masir's own and depend on the
plan's kind. Nothing is unlocked when Core cannot be reached.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.core import get_core
from masir_api.core_auth import Principal
from masir_api.core_client import CoreError
from masir_api.errors import Problem
from masir_api.models import Goal, UserQuotaUsage, UserResourceAction
from masir_api.schemas.subscription import QuotaMetricStatus, UserQuotaStatusResponse

TIER_DEFAULTS: dict[str, dict[str, Any]] = {
    "free": {
        "active_goals": 1,
        "roadmap_reviews": 2,
        "role_suggestions": 5,
        "resource_saves": 50,
        "sms_reminders": 4,
        "project_options": 1,
        "can_view_detailed_market": False,
        "can_use_role_comparison": False,
        "ai_readme_feedback": 0,
    },
    "plus": {
        "active_goals": 3,
        "roadmap_reviews": 30,
        "role_suggestions": 30,
        "resource_saves": 500,
        "sms_reminders": 12,
        "project_options": 3,
        "can_view_detailed_market": True,
        "can_use_role_comparison": True,
        "ai_readme_feedback": 10,
    },
    "org": {
        "active_goals": 2,
        "roadmap_reviews": 30,
        "role_suggestions": 30,
        "resource_saves": 500,
        "sms_reminders": 4,
        "project_options": 3,
        "can_view_detailed_market": True,
        "can_use_role_comparison": True,
        "ai_readme_feedback": 10,
    },
}
LIMIT = "active_roadmaps"


@dataclass(frozen=True, slots=True)
class Plan:
    id: str
    name: dict[str, str]
    limits: Mapping[str, Any]
    org_id: str | None = None

    @property
    def tier(self) -> str:
        """Which monthly caps apply. A plan Masir does not know gets the smallest ones."""
        kind = self.id.removeprefix("masir-")
        return kind if kind in TIER_DEFAULTS else "free"

    @property
    def active_goals(self) -> int | None:
        """``None`` is unlimited, as in Core."""
        value = self.limits.get(LIMIT, TIER_DEFAULTS["free"]["active_goals"])
        return None if value is None else int(value)

    def cap(self, metric: str) -> int:
        return int(TIER_DEFAULTS[self.tier][metric])


async def org_plan(org_id: str) -> Plan | None:
    """The organisation's plan, or ``None`` when Masir is not installed there."""
    try:
        body = await get_core().entitlements(org_id)
    except CoreError as exc:
        if exc.status in {403, 404}:
            return None
        raise
    plan_id = str(body.get("plan_id") or body.get("plan") or "masir-free")
    return Plan(plan_id, body["plan_name"], body.get("limits") or {}, org_id)


async def plan_for(principal: Principal) -> Plan:
    """The plan of the organisation the person works in now, if they belong to it, else the default plan."""
    core = get_core()
    if principal.org_id:
        try:
            member = await core.relation(org_id=principal.org_id, user_id=principal.sub, relation="member")
        except CoreError as exc:
            if exc.code != "org_not_installed":
                raise
            member = False
        if member and (plan := await org_plan(principal.org_id)):
            return plan
    default = await core.default_plan()
    return Plan(str(default["id"]), default["name"], default.get("limits") or {})


async def lock_person(session: AsyncSession, user_id: str) -> None:
    """Serialise one person's limit checks until the transaction ends."""
    await session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": f"masir:{user_id}"})


async def active_goals(session: AsyncSession, user_id: str) -> int:
    return int(
        await session.scalar(select(func.count(Goal.id)).where(Goal.user_id == user_id, Goal.status == "active")) or 0
    )


async def require_goal_slot(session: AsyncSession, user_id: str, plan: Plan) -> None:
    await lock_person(session, user_id)
    limit = plan.active_goals
    if limit is not None and await active_goals(session, user_id) >= limit:
        raise Problem(
            403,
            "goal-limit-reached",
            f"The plan allows {limit} active goal(s). Pause the current goal first; no progress is lost.",
            limit=limit,
        )


def current_period() -> str:
    return datetime.now(UTC).strftime("%Y-%m")


async def consume(session: AsyncSession, user_id: str, metric: str, limit: int) -> bool:
    """Count one use this month. ``False`` when the limit is already used up."""
    column = getattr(UserQuotaUsage, f"{metric}_count")
    period = current_period()
    await session.execute(
        insert(UserQuotaUsage).values(user_id=user_id, period_key=period).on_conflict_do_nothing()
    )
    used = await session.execute(
        update(UserQuotaUsage)
        .where(UserQuotaUsage.user_id == user_id, UserQuotaUsage.period_key == period, column < limit)
        .values({column.key: column + 1})
        .returning(UserQuotaUsage.id)
        .execution_options(synchronize_session=False)
    )
    return used.first() is not None


async def give_back(session: AsyncSession, user_id: str, metric: str) -> None:
    """One use of this month that led to nothing."""
    column = getattr(UserQuotaUsage, f"{metric}_count")
    await session.execute(
        update(UserQuotaUsage)
        .where(UserQuotaUsage.user_id == user_id, UserQuotaUsage.period_key == current_period(), column > 0)
        .values({column.key: column - 1})
        .execution_options(synchronize_session=False)
    )


async def quota_status(session: AsyncSession, user_id: str, plan: Plan) -> UserQuotaStatusResponse:
    period = current_period()
    usage = await session.scalar(
        select(UserQuotaUsage).where(UserQuotaUsage.user_id == user_id, UserQuotaUsage.period_key == period)
    )
    saves = await session.scalar(
        select(func.count(UserResourceAction.id)).where(
            UserResourceAction.user_id == user_id, UserResourceAction.is_saved.is_(True)
        )
    )

    def metric(name: str, used: int, limit: int | None) -> QuotaMetricStatus:
        return QuotaMetricStatus(
            metric=name,
            used=used,
            limit=limit,
            remaining=None if limit is None else max(0, limit - used),
            unlimited=limit is None,
        )

    return UserQuotaStatusResponse(
        tier=plan.tier,
        period_key=period,
        active_goals=metric("active_goals", await active_goals(session, user_id), plan.active_goals),
        roadmap_reviews=metric(
            "roadmap_reviews", usage.roadmap_reviews_count if usage else 0, plan.cap("roadmap_reviews")
        ),
        resource_saves=metric("resource_saves", int(saves or 0), plan.cap("resource_saves")),
        sms_reminders=metric("sms_reminders", usage.sms_reminders_count if usage else 0, plan.cap("sms_reminders")),
    )


async def pause_extra_goals(session: AsyncSession, org_id: str) -> int:
    """After an organisation's plan changed: pause the newest goals above the limit. Nothing is deleted."""
    plan = await org_plan(org_id)
    if plan is None:
        default = await get_core().default_plan()
        plan = Plan(str(default["id"]), default["name"], default.get("limits") or {})
    limit = plan.active_goals
    if limit is None:
        return 0
    people = await session.scalars(
        select(Goal.user_id).where(Goal.billing_org_id == org_id, Goal.status == "active").distinct()
    )
    paused = 0
    for user_id in people.all():
        await lock_person(session, user_id)
        goals = await session.scalars(
            select(Goal).where(Goal.user_id == user_id, Goal.status == "active").order_by(Goal.created_at)
        )
        for goal in goals.all()[limit:]:
            if goal.billing_org_id == org_id:
                goal.status = "paused"
                paused += 1
    return paused
