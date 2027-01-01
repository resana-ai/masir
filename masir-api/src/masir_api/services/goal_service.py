"""Career goals and the skills still missing for them. Every query is limited to the caller's own rows."""

from datetime import UTC, date, datetime
from uuid import UUID

from planner.engine.gap_calculator import GapCalculator, PrioritizedGap, SkillRequirementInput, UserSkillInput
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.errors import Problem, not_found
from masir_api.models import Goal, Role, RoleSkillRequirement, Skill
from masir_api.schemas.goal import (
    GoalCreateRequest,
    GoalListResponse,
    GoalResponse,
    GoalUpdateRequest,
    LearningChoices,
    SkillGapItem,
    SkillGapResponse,
    SkillGapSummary,
)
from masir_api.services.quota_service import Plan, require_goal_slot
from masir_api.services.readiness_service import effective_levels, owned_goal, recompute
from masir_api.utils.jalali import today_in_tehran


def goal_response(goal: Goal) -> GoalResponse:
    return GoalResponse(
        id=goal.id,
        user_id=goal.user_id,
        role_id=goal.role_id,
        role_slug=goal.role.slug,
        role_title_fa=goal.role.title_fa,
        role_title_en=goal.role.title_en,
        role_level=goal.role.level,
        status=goal.status,
        weekly_hours=goal.weekly_hours,
        start_date=goal.start_date,
        target_readiness=goal.target_readiness,
        current_readiness=goal.current_readiness,
        reason=goal.reason,
        ready_by=goal.ready_by,
        learning=LearningChoices.model_validate(goal.learning or {}),
        created_at=goal.created_at,
        updated_at=goal.updated_at,
    )


async def list_goals(session: AsyncSession, user_id: str, plan: Plan) -> GoalListResponse:
    rows = await session.scalars(
        select(Goal).where(Goal.user_id == user_id).options(selectinload(Goal.role)).order_by(Goal.created_at.desc())
    )
    goals = rows.all()
    active = sum(goal.status == "active" for goal in goals)
    return GoalListResponse(
        goals=[goal_response(goal) for goal in goals],
        active_count=active,
        quota_limit=plan.active_goals,
        can_create_more=plan.active_goals is None or active < plan.active_goals,
    )


def _later(day: date | None) -> date | None:
    if day is not None and day <= today_in_tehran():
        raise Problem(422, "invalid-date", "Choose a day in the future", field="ready_by")
    return day


async def create_goal(session: AsyncSession, user_id: str, request: GoalCreateRequest, plan: Plan) -> Goal:
    """The caller commits. The plan limit holds under concurrent requests."""
    if await session.get(Role, request.role_id) is None:
        raise not_found("role")
    await require_goal_slot(session, user_id, plan)
    goal = Goal(
        user_id=user_id,
        role_id=request.role_id,
        status="active",
        weekly_hours=request.weekly_hours,
        start_date=request.start_date,
        target_readiness=request.target_readiness,
        reason=request.reason,
        ready_by=_later(request.ready_by),
        learning=request.learning.model_dump(exclude_none=True),
        billing_org_id=plan.org_id,
    )
    session.add(goal)
    await recompute(session, user_id)
    return await owned_goal(session, goal.id, user_id)


async def update_goal(
    session: AsyncSession, goal_id: UUID, user_id: str, request: GoalUpdateRequest, plan: Plan | None
) -> Goal:
    """``plan`` is needed only to resume a goal, which counts against the limit like a new one."""
    goal = await owned_goal(session, goal_id, user_id)
    sent = request.model_dump(exclude_unset=True)
    changes = {name: value for name, value in sent.items() if value is not None or name in ("reason", "ready_by")}
    if changes.get("ready_by") != goal.ready_by:
        _later(changes.get("ready_by"))
    if changes.get("status") == "active" and goal.status != "active":
        if plan is None:
            raise Problem(503, "core-unavailable", "The plan could not be read")
        await require_goal_slot(session, user_id, plan)
        goal.billing_org_id = plan.org_id
    for field, value in changes.items():
        setattr(goal, field, value)
    await recompute(session, user_id)
    return goal


async def delete_goal(session: AsyncSession, goal_id: UUID, user_id: str) -> None:
    await session.delete(await owned_goal(session, goal_id, user_id))


async def prerequisites(session: AsyncSession, skill_ids: list[UUID]) -> dict[UUID, list[UUID]]:
    """Which of these skills must be learned before which, from the editorial taxonomy."""
    rows = await session.execute(select(Skill.id, Skill.prerequisite_skill_ids).where(Skill.id.in_(skill_ids)))
    wanted = set(skill_ids)
    return {skill_id: [UUID(p) for p in needed if UUID(p) in wanted] for skill_id, needed in rows.all()}


async def prioritized_gaps(
    session: AsyncSession, user_id: str, requirements: list[RoleSkillRequirement]
) -> tuple[list[PrioritizedGap], list[PrioritizedGap]]:
    needs = await prerequisites(session, [r.skill_id for r in requirements])
    unblocks: dict[UUID, list[UUID]] = {}
    for skill_id, needed in needs.items():
        for prerequisite in needed:
            unblocks.setdefault(prerequisite, []).append(skill_id)
    result = GapCalculator().calculate_gaps(
        [
            SkillRequirementInput(
                skill_id=r.skill_id,
                skill_name_fa=r.skill_name_fa,
                skill_name_en=r.skill_name_en,
                importance="essential" if r.importance == "essential" else "bonus",
                required_level=r.min_level,
                market_demand=r.market_demand,
                unblocks_skill_ids=unblocks.get(r.skill_id, []),
            )
            for r in requirements
        ],
        [UserSkillInput(skill_id=k, level=v) for k, v in (await effective_levels(session, user_id)).items()],
    )
    return result.essential_gaps, result.bonus_gaps


async def goal_gaps(session: AsyncSession, goal_id: UUID, user_id: str) -> SkillGapResponse:
    goal = await owned_goal(session, goal_id, user_id)
    essential, bonus = await prioritized_gaps(session, user_id, goal.role.skill_requirements)
    total = len(goal.role.skill_requirements)
    gaps = len(essential) + len(bonus)
    return SkillGapResponse(
        goal_id=goal.id,
        role_id=goal.role.id,
        role_title_fa=goal.role.title_fa,
        role_title_en=goal.role.title_en,
        summary=SkillGapSummary(
            total_required_skills=total,
            covered_skills_count=total - gaps,
            gap_skills_count=gaps,
            readiness_percentage=round(goal.current_readiness * 100, 1),
            essential_gaps_count=len(essential),
            bonus_gaps_count=len(bonus),
            total_estimated_hours=sum(g.estimated_hours for g in [*essential, *bonus]),
        ),
        essential_gaps=[SkillGapItem(**vars(g)) for g in essential],
        bonus_gaps=[SkillGapItem(**vars(g)) for g in bonus],
        computed_at=datetime.now(UTC),
    )
