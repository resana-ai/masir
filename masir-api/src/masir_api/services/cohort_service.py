"""Cohorts of an organisation.

An organisation sees totals, and only from ten members up. It sees one member's progress only while that member
shares it, which they choose when joining and can take back at any time.
"""

import hashlib
import secrets
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.core import get_core
from masir_api.core_auth import Principal
from masir_api.core_client import CoreError
from masir_api.errors import Problem, not_found
from masir_api.models import Cohort, CohortMember, Goal, Milestone, Roadmap, Role, WeeklyPlan
from masir_api.schemas.org import (
    ChallengingSkill,
    CohortAnalyticsResponse,
    CohortCreateRequest,
    CohortMemberProgress,
    CohortSummary,
    MyCohort,
    ShareLevel,
)
from masir_api.services.outbox import withdraw_share
from masir_api.services.quota_service import lock_person
from masir_api.services.rate_limit import ORGANISATION, allow
from masir_api.services.readiness_service import effective_levels

K_ANONYMITY = 10
SMALL_CELL = 5
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
BUCKETS = ((0, "0"), (2, "1-2"), (5, "3-5"))


async def require_org_admin(principal: Principal) -> str:
    """The organisation the caller works in, after Core confirmed they are its admin or owner."""
    if not principal.org_id:
        raise Problem(400, "org-required", "Choose an organisation first")
    if not await get_core().relation(org_id=principal.org_id, user_id=principal.sub, relation="admin"):
        raise Problem(403, "forbidden", "Only an admin of the organisation can do this")
    await allow("organisation", principal.org_id, ORGANISATION)
    return principal.org_id


def _hash(code: str) -> str:
    return hashlib.sha256(code.strip().upper().replace("-", "").encode()).hexdigest()


async def create_cohort(
    session: AsyncSession, org_id: str, user_id: str, request: CohortCreateRequest
) -> tuple[Cohort, str]:
    """The join code is returned once; only its hash is kept."""
    if request.role_id and await session.get(Role, request.role_id) is None:
        raise not_found("role")
    raw = "".join(secrets.choice(CODE_ALPHABET) for _ in range(12))
    cohort = Cohort(
        org_id=org_id,
        name=request.name,
        role_id=request.role_id,
        status="active",
        join_code_hash=_hash(raw),
        expires_at=datetime.now(UTC) + timedelta(days=request.valid_days),
        capacity=request.capacity,
        created_by=user_id,
    )
    session.add(cohort)
    await session.flush()
    return cohort, f"{raw[:4]}-{raw[4:8]}-{raw[8:]}"


async def org_cohort(session: AsyncSession, cohort_id: UUID, org_id: str) -> Cohort:
    cohort = await session.scalar(select(Cohort).where(Cohort.id == cohort_id, Cohort.org_id == org_id))
    if cohort is None:
        raise not_found("cohort")
    return cohort


async def _member_count(session: AsyncSession, cohort_id: UUID) -> int:
    return int(
        await session.scalar(select(func.count(CohortMember.id)).where(CohortMember.cohort_id == cohort_id)) or 0
    )


async def _summaries(session: AsyncSession, *where: ColumnElement[bool]) -> list[CohortSummary]:
    """The newest five hundred, with their role and number of members in one query."""
    members = select(func.count(CohortMember.id)).where(CohortMember.cohort_id == Cohort.id).scalar_subquery()
    rows = await session.execute(
        select(Cohort, Role.title_fa, members)
        .outerjoin(Role, Role.id == Cohort.role_id)
        .where(*where)
        .order_by(Cohort.created_at.desc())
        .limit(500)
    )
    return [
        CohortSummary(
            id=cohort.id,
            name=cohort.name,
            role_id=cohort.role_id,
            target_role=role,
            member_count=count,
            capacity=cohort.capacity,
            status=cohort.status,
            expires_at=cohort.expires_at,
            created_at=cohort.created_at,
        )
        for cohort, role, count in rows
    ]


async def summary(session: AsyncSession, cohort: Cohort) -> CohortSummary:
    return (await _summaries(session, Cohort.id == cohort.id))[0]


async def list_cohorts(session: AsyncSession, org_id: str) -> list[CohortSummary]:
    return await _summaries(session, Cohort.org_id == org_id)


async def _goals(session: AsyncSession, cohort: Cohort, *, sharing_only: bool = False) -> dict[str, Goal]:
    """Each member's goal for the cohort's role, or their latest one when the cohort has no role."""
    members = select(CohortMember.user_id).where(CohortMember.cohort_id == cohort.id)
    if sharing_only:
        members = members.where(*_sharing())
    query = (
        select(Goal)
        .where(Goal.user_id.in_(members), Goal.status.in_(["active", "achieved"]))
        .options(selectinload(Goal.role).selectinload(Role.skill_requirements))
        .order_by(Goal.created_at, Goal.id)
    )
    if cohort.role_id:
        query = query.where(Goal.role_id == cohort.role_id)
    return {goal.user_id: goal for goal in (await session.scalars(query)).all()}


async def _completed(session: AsyncSession, goals: list[UUID]) -> Counter[UUID]:
    rows = await session.execute(
        select(Roadmap.goal_id, func.count(Milestone.id))
        .join(Milestone, Milestone.roadmap_id == Roadmap.id)
        .where(Roadmap.goal_id.in_(goals), Milestone.status == "completed")
        .group_by(Roadmap.goal_id)
    )
    return Counter(dict(rows.all()))


async def _active(session: AsyncSession, goals: list[UUID]) -> set[UUID]:
    """Goals with work logged in a week that ended at most a week ago."""
    rows = await session.scalars(
        select(WeeklyPlan.goal_id).where(
            WeeklyPlan.goal_id.in_(goals),
            WeeklyPlan.completed_hours > 0,
            WeeklyPlan.end_date >= date.today() - timedelta(days=7),
        )
    )
    return set(rows.all())


def _bucket(count: int) -> str:
    return next((label for top, label in BUCKETS if count <= top), "6+")


def suppress(cells: dict[str, int]) -> dict[str, int | None]:
    """Hide cells under five, and a second one when a single hidden cell could be worked out from the total."""
    small = {label for label, count in cells.items() if 0 < count < SMALL_CELL}
    if len(small) == 1 and (rest := [label for label, count in cells.items() if label not in small and count]):
        small.add(min(rest, key=lambda label: cells[label]))
    return {label: None if label in small else count for label, count in cells.items()}


async def analytics(session: AsyncSession, cohort: Cohort) -> CohortAnalyticsResponse:
    members = await _member_count(session, cohort.id)
    goals = await _goals(session, cohort)
    # both the group and the part of it that can be measured must be large enough
    enough = members >= K_ANONYMITY and len(goals) >= K_ANONYMITY
    response = CohortAnalyticsResponse(
        cohort_id=cohort.id, cohort_name=cohort.name, member_count=members, k_anonymity_satisfied=enough
    )
    if not enough:
        return response
    ids = [goal.id for goal in goals.values()]
    completed, active = await _completed(session, ids), await _active(session, ids)
    cells = {label: 0 for _, label in BUCKETS} | {"6+": 0}
    missing: Counter[UUID] = Counter()
    names = {}
    for user_id, goal in goals.items():
        cells[_bucket(completed[goal.id])] += 1
        levels = await effective_levels(session, user_id)
        for need in goal.role.skill_requirements:
            names[need.skill_id] = need
            if need.importance == "essential" and levels.get(need.skill_id, 0) < need.min_level:
                missing[need.skill_id] += 1
    response.average_readiness_percentage = round(sum(g.current_readiness for g in goals.values()) / len(goals) * 100)
    if SMALL_CELL <= len(active) <= len(goals) - SMALL_CELL:
        response.active_weekly_percentage = round(len(active) / len(goals) * 100)
    response.milestone_distribution = suppress(cells)
    response.top_challenging_skills = [
        ChallengingSkill(
            skill_id=skill_id,
            skill_name_fa=names[skill_id].skill_name_fa,
            skill_name_en=names[skill_id].skill_name_en,
            members_missing_percentage=round(count / len(goals) * 100),
        )
        for skill_id, count in missing.most_common(5)
        if count >= SMALL_CELL
    ]
    return response


def _sharing() -> tuple[ColumnElement[bool], ...]:
    # Older versions could set the level even when Core refused the grant.
    return (
        CohortMember.share_level == "individual",
        CohortMember.grant_id.is_not(None),
        CohortMember.consented_at.is_not(None),
    )


async def sharing_members(session: AsyncSession, cohort: Cohort) -> list[CohortMemberProgress]:
    """Only members who share their own progress. The others are not listed, not even by id."""
    rows = await session.scalars(
        select(CohortMember)
        .where(CohortMember.cohort_id == cohort.id, *_sharing())
        .order_by(CohortMember.joined_at)
    )
    goals = await _goals(session, cohort, sharing_only=True)
    return await _progress(session, list(rows.all()), goals)


async def sharing_preview(session: AsyncSession, cohort_id: UUID, user_id: str) -> CohortMemberProgress:
    """Compute exactly what the admin report would show, without changing consent."""
    member, cohort = await membership(session, cohort_id, user_id)
    query = select(Goal).where(Goal.user_id == user_id, Goal.status.in_(["active", "achieved"]))
    if cohort.role_id:
        query = query.where(Goal.role_id == cohort.role_id)
    latest = await session.scalar(query.order_by(Goal.created_at.desc(), Goal.id.desc()).limit(1))
    [preview] = await _progress(session, [member], {user_id: latest} if latest else {})
    return preview


async def _progress(
    session: AsyncSession, members: list[CohortMember], goals: dict[str, Goal]
) -> list[CohortMemberProgress]:
    ids = [goal.id for goal in goals.values()]
    completed, active = await _completed(session, ids), await _active(session, ids)
    found = []
    for member in members:
        goal = goals.get(member.user_id)
        found.append(
            CohortMemberProgress(
                user_id=member.user_id,
                joined_at=member.joined_at,
                consented_at=member.consented_at,
                role_id=goal.role_id if goal else None,
                readiness_percentage=round(goal.current_readiness * 100, 1) if goal else None,
                milestones_completed=completed[goal.id] if goal else 0,
                active_this_week=bool(goal and goal.id in active),
            )
        )
    return found


# ---------------------------------------------------------------- the member's side


async def join(session: AsyncSession, principal: Principal, code: str, share_level: ShareLevel) -> CohortMember:
    await lock_person(session, principal.sub)
    cohort = await session.scalar(select(Cohort).where(Cohort.join_code_hash == _hash(code)).with_for_update())
    refused = Problem(410, "join-code-invalid", "This code is not valid or has expired")
    if cohort is None:
        raise refused
    member = await _membership(session, cohort.id, principal.sub)
    if member is None:
        full = await _member_count(session, cohort.id) >= cohort.capacity
        if cohort.status != "active" or cohort.expires_at < datetime.now(UTC) or full:
            raise refused
        member = CohortMember(cohort_id=cohort.id, user_id=principal.sub, share_level="aggregate_only")
        session.add(member)
        await session.flush()
    await set_sharing(session, member, cohort, share_level)
    return member


async def _membership(session: AsyncSession, cohort_id: UUID, user_id: str) -> CohortMember | None:
    return await session.scalar(
        select(CohortMember).where(CohortMember.cohort_id == cohort_id, CohortMember.user_id == user_id)
    )


async def membership(session: AsyncSession, cohort_id: UUID, user_id: str) -> tuple[CohortMember, Cohort]:
    await lock_person(session, user_id)
    member = await _membership(session, cohort_id, user_id)
    if member is None:
        raise not_found("cohort")
    return member, await session.get_one(Cohort, cohort_id)


async def set_sharing(session: AsyncSession, member: CohortMember, cohort: Cohort, level: ShareLevel) -> None:
    if level == "individual":
        if member.share_level == level and member.grant_id and member.consented_at:
            return
        member.grant_id = await get_core().share_grant(
            user_id=member.user_id, org_id=cohort.org_id, cohort_id=str(cohort.id)
        )
        member.consented_at = datetime.now(UTC)
    else:
        if member.grant_id:
            withdraw_share(session, cohort.org_id, member.grant_id)
        member.grant_id = None
        member.consented_at = None
    member.share_level = level


async def my_cohorts(session: AsyncSession, user_id: str) -> list[MyCohort]:
    rows = await session.execute(
        select(CohortMember, Cohort)
        .join(Cohort, Cohort.id == CohortMember.cohort_id)
        .where(CohortMember.user_id == user_id)
        .order_by(CohortMember.joined_at.desc())
    )
    return [await my_cohort(session, member, cohort) for member, cohort in rows.all()]


async def my_cohort(session: AsyncSession, member: CohortMember, cohort: Cohort) -> MyCohort:
    role = await session.get(Role, cohort.role_id) if cohort.role_id else None
    try:
        organisation = await get_core().organisation_name(cohort.org_id)
    except CoreError:
        organisation = None
    return MyCohort(
        cohort_id=cohort.id,
        program_name=cohort.name,
        organization_name=organisation,
        role_id=cohort.role_id,
        target_role=role.title_fa if role else None,
        status=cohort.status,
        share_level=member.share_level if member.grant_id and member.consented_at else "aggregate_only",
        joined_at=member.joined_at,
    )
