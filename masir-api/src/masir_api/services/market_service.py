"""Market demand for a role, counted from real job postings in Resana Core.

Under 30 postings no share is published. Skills the postings name outside our taxonomy keep their name and
have no id.
"""

import logging
from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from planner.aggregation.market_aggregation import MarketAggregator, MarketSnapshot
from planner.models.posting import JobPosting
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.core import get_core
from masir_api.errors import not_found
from masir_api.models import MarketDemandSnapshot, Role, RoleSkillRequirement, Skill
from masir_api.schemas.role import MarketDemandResponse, MarketSummary, ObservationWindow, SkillDemandItem
from masir_api.services.normalizer import TextNormalizer

logger = logging.getLogger(__name__)

THRESHOLD = 30
WINDOW_DAYS = 180
MAX_SKILLS = 50


async def skill_index(session: AsyncSession) -> dict[str, Skill]:
    """Every taxonomy skill under its normalised Persian and English name."""
    index: dict[str, Skill] = {}
    for skill in (await session.scalars(select(Skill).order_by(Skill.name_en))).all():
        for name in (skill.name_fa, skill.name_en):
            index.setdefault(TextNormalizer.normalize(name), skill)
    return index


async def aggregate(session: AsyncSession, role: Role, *, city: str | None = None) -> MarketSnapshot:
    """Read the postings of the last 180 days for the role's titles and count their skills."""
    today = date.today()
    found = {}
    for title in dict.fromkeys([role.title_fa, role.title_en]):
        for job in await get_core().jobs(title, posted_days=WINDOW_DAYS, city=city):
            found[str(job["id"])] = job
    index = await skill_index(session)

    def names(raw: Iterable[str]) -> list[str]:
        known = (index.get(TextNormalizer.normalize(str(name))) for name in raw)
        return list({s.name_en if s else str(n) for s, n in zip(known, raw, strict=True)})

    postings = [
        JobPosting(
            id=job_id,
            title=str(job.get("title") or ""),
            company=str(job.get("org_name") or ""),
            posted_date=today,
            skills=names(list(job.get("skills") or [])),
            location=str(job.get("city") or ""),
            remote=job.get("remote_type") == "remote",
        )
        for job_id, job in found.items()
    ]
    window = (today - timedelta(days=WINDOW_DAYS), today)
    return MarketAggregator().aggregate_market_demand(str(role.id), postings, window)


async def refresh(session: AsyncSession, role_id: UUID) -> MarketDemandSnapshot:
    """Store a new snapshot and put its shares on the role's requirements. The caller commits."""
    role = await session.scalar(
        select(Role).where(Role.id == role_id).options(selectinload(Role.skill_requirements))
    )
    if role is None:
        raise not_found("role")
    result = await aggregate(session, role)
    shares = {d.skill_name: d.demand_percentage for d in result.skill_demands or []}
    snapshot = MarketDemandSnapshot(
        role_id=role.id,
        sample_size=result.sample_size,
        observation_start=result.observation_window.start_date,
        observation_end=result.observation_window.end_date,
        data_source="resana",
        skill_breakdown={name: round(share, 1) for name, share in list(shares.items())[:MAX_SKILLS]},
        cities=[city for city in result.market_summary.cities if city],
        remote_percentage=result.market_summary.remote_percentage,
        computed_at=datetime.now(UTC),
    )
    session.add(snapshot)
    taxonomy = await session.scalars(select(Skill).where(Skill.id.in_([r.skill_id for r in role.skill_requirements])))
    names = {skill.id: skill.name_en for skill in taxonomy.all()}
    for requirement in role.skill_requirements:
        requirement.market_demand = _share(requirement, names, shares, result.insufficient_data)
    await session.flush()
    return snapshot


def _share(
    requirement: RoleSkillRequirement, names: dict[UUID, str], shares: dict[str, float], insufficient: bool
) -> float | None:
    if insufficient:
        return None
    return round(shares.get(names[requirement.skill_id].lower().strip(), 0.0) / 100, 4)


async def refresh_stale(session: AsyncSession, *, older_than: timedelta = timedelta(days=1)) -> int:
    """Used by the background worker: every role once a day."""
    fresh = select(MarketDemandSnapshot.role_id).where(
        MarketDemandSnapshot.computed_at > datetime.now(UTC) - older_than
    )
    roles = (await session.scalars(select(Role.id).where(Role.id.not_in(fresh)))).all()
    for role_id in roles:
        await refresh(session, role_id)
        await session.commit()
    return len(roles)


async def market_demand(session: AsyncSession, role: Role, *, city: str | None = None) -> MarketDemandResponse:
    """The stored figures for the whole market, or a live count for one city."""
    if city:
        live = await aggregate(session, role, city=city)
        return await _response(
            session,
            role,
            sample=live.sample_size,
            window=ObservationWindow(
                start_date=live.observation_window.start_date, end_date=live.observation_window.end_date
            ),
            breakdown={d.skill_name: d.demand_percentage for d in (live.skill_demands or [])[:MAX_SKILLS]},
            cities=[city] if live.sample_size else [],
            remote=live.market_summary.remote_percentage,
            computed_at=datetime.now(UTC),
        )
    snapshot = await session.scalar(
        select(MarketDemandSnapshot)
        .where(MarketDemandSnapshot.role_id == role.id)
        .order_by(MarketDemandSnapshot.computed_at.desc())
        .limit(1)
    )
    today = date.today()
    if snapshot is None:
        window = ObservationWindow(start_date=today - timedelta(days=WINDOW_DAYS), end_date=today)
        return await _response(session, role, sample=0, window=window, breakdown={}, cities=[], remote=0.0)
    return await _response(
        session,
        role,
        sample=snapshot.sample_size,
        window=ObservationWindow(start_date=snapshot.observation_start, end_date=snapshot.observation_end),
        breakdown=snapshot.skill_breakdown or {},
        cities=snapshot.cities or [],
        remote=snapshot.remote_percentage or 0.0,
        computed_at=snapshot.computed_at,
    )


async def _response(
    session: AsyncSession,
    role: Role,
    *,
    sample: int,
    window: ObservationWindow,
    breakdown: dict[str, float],
    cities: list[str],
    remote: float,
    computed_at: datetime | None = None,
) -> MarketDemandResponse:
    insufficient = sample < THRESHOLD
    index = await skill_index(session) if breakdown and not insufficient else {}
    essential = {r.skill_id for r in role.skill_requirements if r.importance == "essential"}
    demands = []
    for name, percentage in breakdown.items() if not insufficient else ():
        skill = index.get(TextNormalizer.normalize(name))
        demands.append(
            SkillDemandItem(
                skill_id=skill.id if skill else None,
                skill_name_fa=skill.name_fa if skill else name,
                skill_name_en=skill.name_en if skill else name,
                demand_percentage=percentage,
                sample_size=sample,
                observation_window=window,
                essential=bool(skill and skill.id in essential),
            )
        )
    return MarketDemandResponse(
        role_id=role.id,
        slug=role.slug,
        title_fa=role.title_fa,
        title_en=role.title_en,
        level=role.level,
        sample_size=sample,
        insufficient_data=insufficient,
        observation_window=window,
        skill_demands=demands,
        market_summary=MarketSummary(
            total_postings=sample,
            cities=cities,
            remote_percentage=remote,
            insufficient_data=insufficient,
            window=window,
        ),
        computed_at=computed_at or datetime.now(UTC),
    )
