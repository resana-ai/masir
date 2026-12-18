"""Two or three roles beside each other, from the same figures the goal page uses. Nothing is ranked or recommended."""

import math
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.errors import not_found
from masir_api.models import Goal, Role
from masir_api.schemas.neighbours import ComparedPath, PathComparison, PathGap
from masir_api.services import neighbours
from masir_api.services.goal_service import prioritized_gaps
from masir_api.services.readiness_service import ReadinessCalculator, effective_levels


async def compare_paths(session: AsyncSession, user_id: str, role_ids: list[UUID], weekly_hours: int) -> PathComparison:
    wanted = list(dict.fromkeys(role_ids))
    found = await session.scalars(select(Role).where(Role.id.in_(wanted)).options(selectinload(Role.skill_requirements)))
    roles = {role.id: role for role in found}
    if len(roles) != len(wanted):
        raise not_found("role")
    levels = await effective_levels(session, user_id)
    goals = await session.execute(
        select(Goal.role_id, Goal.id).where(Goal.user_id == user_id, Goal.role_id.in_(wanted), Goal.status == "active")
    )
    running = dict(goals.all())
    gaps = {}
    for role_id in wanted:
        essential, bonus = await prioritized_gaps(session, user_id, roles[role_id].skill_requirements)
        gaps[role_id] = [*essential, *bonus]
    shared = set.intersection(*({gap.skill_id for gap in missing} for missing in gaps.values()))
    # one after the other: they share this database session
    openings = {role_id: await neighbours.role_openings(session, str(role_id)) for role_id in wanted}
    paths = []
    for role_id in wanted:
        role, missing = roles[role_id], gaps[role_id]
        hours = sum(gap.estimated_hours for gap in missing)
        paths.append(
            ComparedPath(
                role_id=role.id,
                role_slug=role.slug,
                role_title_fa=role.title_fa,
                role_title_en=role.title_en,
                goal_id=running.get(role_id),
                readiness_percentage=ReadinessCalculator.calculate(role.skill_requirements, levels, 1.0)[0],
                gaps=[
                    PathGap(
                        skill_id=gap.skill_id,
                        skill_name_fa=gap.skill_name_fa,
                        skill_name_en=gap.skill_name_en,
                        importance=gap.importance,
                        current_level=gap.current_level,
                        required_level=gap.required_level,
                        shared=gap.skill_id in shared,
                    )
                    for gap in missing
                ],
                hours=hours,
                weeks=math.ceil(hours / weekly_hours),
                openings=openings[role_id],
            )
        )
    return PathComparison(weekly_hours=weekly_hours, checked_at=datetime.now(UTC), paths=paths)
