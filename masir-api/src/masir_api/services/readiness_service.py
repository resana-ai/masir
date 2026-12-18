"""
Readiness Calculation Engine & Service.

Calculates job market readiness as the mathematical coverage percentage of
active market posting requirements without deceptive employment promises.

Complies strictly with Constitution Principle I:
- Readiness metric strictly denotes mathematical coverage percentage (0-100%)
- Explicitly disclaims hiring probability, employment certainty, or interview success
- Statistical sample size disclosure (flags insufficient data when postings < 30)
- Configurable target threshold (default 70%, 50-90% range)
- Emits outbox events upon threshold crossing
"""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.errors import not_found
from masir_api.models import (
    Goal,
    MarketDemandSnapshot,
    Milestone,
    ReadinessSnapshot,
    Roadmap,
    Role,
    RoleSkillRequirement,
    SkillEvidence,
    UserSkill,
)
from masir_api.schemas.readiness import (
    CoveredSkillItem,
    HistoricalReadinessPoint,
    MissingSkillItem,
    ReadinessReportResponse,
)
from masir_api.services.next_step_service import NextStepService
from masir_api.services.outbox import announce

DISCLAIMER_FA = (
    "درصد آمادگی فقط نشان می‌دهد مهارت‌های شما چقدر از نیازهای این شغل را پوشش می‌دهد. "
    "این عدد احتمال استخدام یا قبولی در مصاحبه نیست و کاری را تضمین نمی‌کند."
)
DISCLAIMER_EN = (
    "Readiness percentage is strictly the mathematical coverage of job posting requirements "
    "and does not represent employment probability, hiring likelihood, or job guarantee."
)
MINIMUM_STATISTICAL_SAMPLE_SIZE = 30


class ReadinessCalculator:
    """
    Pure mathematical readiness computation engine.

    Zero probabilistic assumptions, deterministic requirement coverage.
    """

    @classmethod
    def calculate(
        cls,
        requirements: list[RoleSkillRequirement],
        user_skills_map: dict[UUID, int],
        target_readiness: float,
    ) -> tuple[float, bool, list[CoveredSkillItem], list[MissingSkillItem], int, int, int]:
        """
        Compute mathematical readiness coverage against requirements.

        Returns:
            Tuple of:
            - readiness_percentage (0.0 to 100.0)
            - threshold_reached (bool)
            - covered_skills (List[CoveredSkillItem])
            - missing_skills (List[MissingSkillItem])
            - covered_count (int)
            - total_essential_count (int)
            - total_required_count (int)
        """
        covered_skills: list[CoveredSkillItem] = []
        missing_skills: list[MissingSkillItem] = []

        essential_reqs = [r for r in requirements if r.importance == "essential"]
        total_essential_count = len(essential_reqs)
        total_required_count = len(requirements)

        covered_essential_count = 0

        for req in requirements:
            current_level = user_skills_map.get(req.skill_id, 0)
            if current_level >= req.min_level:
                covered_skills.append(
                    CoveredSkillItem(
                        skill_id=req.skill_id,
                        skill_name_fa=req.skill_name_fa,
                        skill_name_en=req.skill_name_en,
                        importance=req.importance,
                        required_level=req.min_level,
                        current_level=current_level,
                    )
                )
                if req.importance == "essential":
                    covered_essential_count += 1
            else:
                gap_size = req.min_level - current_level
                missing_skills.append(
                    MissingSkillItem(
                        skill_id=req.skill_id,
                        skill_name_fa=req.skill_name_fa,
                        skill_name_en=req.skill_name_en,
                        importance=req.importance,
                        required_level=req.min_level,
                        current_level=current_level,
                        gap_size=gap_size,
                        market_demand=req.market_demand,
                    )
                )

        # Primary metric: mathematical coverage of essential skills
        if total_essential_count > 0:
            readiness_percentage = round((covered_essential_count / total_essential_count) * 100.0, 1)
        elif total_required_count > 0:
            readiness_percentage = round((len(covered_skills) / total_required_count) * 100.0, 1)
        else:
            readiness_percentage = 0.0

        # Clamp between 0.0 and 100.0
        readiness_percentage = max(0.0, min(100.0, readiness_percentage))

        # Check threshold
        threshold_target_pct = round(target_readiness * 100.0, 1)
        threshold_reached = readiness_percentage >= threshold_target_pct

        # Sort missing skills: essential first, then highest market demand descending
        missing_skills.sort(
            key=lambda item: (
                0 if item.importance == "essential" else 1,
                -(item.market_demand or 0.0),
                -item.gap_size,
            )
        )

        return (
            readiness_percentage,
            threshold_reached,
            covered_skills,
            missing_skills,
            len(covered_skills),
            total_essential_count,
            total_required_count,
        )


class Levels(dict[UUID, int]):
    """What the person can do per skill: their own rating or live evidence, whichever is higher."""


async def effective_levels(session: AsyncSession, user_id: str) -> Levels:
    levels = Levels()
    own = await session.execute(select(UserSkill.skill_id, UserSkill.level).where(UserSkill.user_id == user_id))
    proof = await session.execute(
        select(SkillEvidence.skill_id, SkillEvidence.level).where(
            SkillEvidence.user_id == user_id, SkillEvidence.skill_id.is_not(None), SkillEvidence.level.is_not(None)
        )
    )
    for skill_id, level in [*own.all(), *proof.all()]:
        if skill_id is None or level is None:
            continue
        levels[skill_id] = max(level, levels.get(skill_id, 0))
    return levels


async def owned_goal(session: AsyncSession, goal_id: UUID, user_id: str) -> Goal:
    goal = await session.scalar(
        select(Goal)
        .where(Goal.id == goal_id, Goal.user_id == user_id)
        .options(selectinload(Goal.role).selectinload(Role.skill_requirements))
    )
    if goal is None:
        raise not_found("goal")
    return goal


async def current_goal_id(session: AsyncSession, user_id: str, goal_id: UUID | None = None) -> UUID:
    """The given goal if it is the caller's, else their latest active one."""
    query = select(Goal.id).where(Goal.user_id == user_id)
    query = query.where(Goal.id == goal_id) if goal_id else query.where(Goal.status == "active")
    found = await session.scalar(query.order_by(Goal.created_at.desc()).limit(1))
    if found is None:
        raise not_found("goal")
    return found


async def current_roadmap(session: AsyncSession, goal_id: UUID) -> Roadmap | None:
    """The roadmap the person activated. A draft is not followed until they accept it."""
    return await session.scalar(
        select(Roadmap)
        .where(Roadmap.goal_id == goal_id, Roadmap.status.in_(["active", "completed"]))
        .options(selectinload(Roadmap.milestones).selectinload(Milestone.practice_projects))
        .order_by(Roadmap.version.desc())
        .limit(1)
    )


async def recompute(session: AsyncSession, user_id: str) -> None:
    """Measure the person's open goals again after their skills changed. The caller commits.

    ``masir.goal.readiness_reached`` is announced once per goal, when it first reaches the target.
    """
    await session.flush()
    levels = await effective_levels(session, user_id)
    goals = await session.scalars(
        select(Goal)
        .where(Goal.user_id == user_id, Goal.status.in_(["active", "paused"]))
        .options(selectinload(Goal.role).selectinload(Role.skill_requirements))
        .with_for_update(of=Goal)
    )
    for goal in goals.all():
        percentage, reached, *_ = ReadinessCalculator.calculate(
            requirements=goal.role.skill_requirements,
            user_skills_map=levels,
            target_readiness=goal.target_readiness,
        )
        done = await session.scalar(
            select(func.count(Milestone.id))
            .join(Roadmap)
            .where(Roadmap.goal_id == goal.id, Milestone.status == "completed")
        )
        last = await session.scalar(
            select(ReadinessSnapshot)
            .where(ReadinessSnapshot.goal_id == goal.id)
            .order_by(ReadinessSnapshot.recorded_at.desc())
            .limit(1)
        )
        if last is None or (last.readiness_percentage, last.milestones_completed) != (percentage, done):
            session.add(
                ReadinessSnapshot(
                    user_id=user_id, goal_id=goal.id, readiness_percentage=percentage, milestones_completed=done or 0
                )
            )
        goal.current_readiness = percentage / 100.0
        if reached and goal.readiness_reached_at is None:
            goal.readiness_reached_at = datetime.now(UTC)
            announce(
                session,
                "masir.goal.readiness_reached",
                key=str(goal.id),
                user_id=user_id,
                data={"goal_id": str(goal.id), "role_id": str(goal.role_id), "level": goal.role.level},
            )
    await session.flush()


async def history(session: AsyncSession, goal_id: UUID) -> list[HistoricalReadinessPoint]:
    rows = await session.scalars(
        select(ReadinessSnapshot)
        .where(ReadinessSnapshot.goal_id == goal_id)
        .order_by(ReadinessSnapshot.recorded_at.desc())
        .limit(1000)
    )
    return [HistoricalReadinessPoint.model_validate(row) for row in reversed(rows.all())]


async def sample_size(session: AsyncSession, role_id: UUID) -> int:
    """How many postings the role's current demand figures rest on."""
    return int(
        await session.scalar(
            select(MarketDemandSnapshot.sample_size)
            .where(MarketDemandSnapshot.role_id == role_id)
            .order_by(MarketDemandSnapshot.computed_at.desc())
            .limit(1)
        )
        or 0
    )


async def readiness_report(session: AsyncSession, goal_id: UUID, user_id: str) -> ReadinessReportResponse:
    """Read only: opening the page announces nothing and stores nothing."""
    goal = await owned_goal(session, goal_id, user_id)
    postings = await sample_size(session, goal.role_id)
    percentage, reached, covered, missing, covered_count, essential, total = ReadinessCalculator.calculate(
        requirements=goal.role.skill_requirements,
        user_skills_map=await effective_levels(session, user_id),
        target_readiness=goal.target_readiness,
    )
    roadmap = await current_roadmap(session, goal.id)
    step = next((m for m in roadmap.milestones if m.status in {"in_progress", "not_started"}), None) if roadmap else None
    return ReadinessReportResponse(
        goal_id=goal.id,
        role_id=goal.role_id,
        role_title_fa=goal.role.title_fa,
        role_title_en=goal.role.title_en,
        role_slug=goal.role.slug,
        readiness_percentage=percentage,
        target_readiness=goal.target_readiness,
        threshold_reached=reached,
        covered_skills_count=covered_count,
        total_essential_skills=essential,
        total_required_skills=total,
        sample_size=postings,
        is_data_sufficient=postings >= MINIMUM_STATISTICAL_SAMPLE_SIZE,
        disclaimer_fa=DISCLAIMER_FA,
        disclaimer_en=DISCLAIMER_EN,
        covered_skills=covered,
        missing_skills=missing,
        historical_trend=await history(session, goal.id),
        next_steps=NextStepService.generate_next_steps(
            role_title_fa=goal.role.title_fa,
            covered_skills=covered,
            missing_skills=missing,
            threshold_reached=reached,
            target_readiness=goal.target_readiness,
            next_milestone_title_fa=step.title if step else None,
            next_milestone_title_en=step.title if step else None,
        ),
        evaluated_at=datetime.now(UTC),
    )
