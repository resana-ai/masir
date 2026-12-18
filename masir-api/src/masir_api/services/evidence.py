"""Owner-only history. A completed project may support several different skills."""

from datetime import UTC, datetime
from uuid import UUID

from pydantic import HttpUrl, ValidationError
from sqlalchemy import String, and_, cast, false, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.errors import Problem, not_found
from masir_api.models import Milestone, PracticeProject, ProjectEvidence, Roadmap, Skill, SkillEvidence
from masir_api.schemas.neighbours import EvidencePage, EvidenceSkill, HistoryEntry, ProjectLink, Source
from masir_api.services.normalizer import has_words, search_words


def _safe_link(raw: object) -> str | None:
    if not isinstance(raw, str) or not raw:
        return None
    try:
        url = HttpUrl(raw)
    except ValidationError:
        return None
    return None if url.username or url.password else str(url)


def _entry(row: SkillEvidence, skill: Skill | None, milestone: Milestone | None) -> HistoryEntry:
    editable = milestone is not None and milestone.status == "completed"
    details = row.details or {}
    return HistoryEntry(
        id=row.id,
        source=row.source,
        title=milestone.title if milestone else None,
        received_at=row.created_at,
        skill_id=row.skill_id,
        skill_name_fa=skill.name_fa if skill else None,
        skill_name_en=skill.name_en if skill else None,
        level=row.level,
        url=_safe_link(details.get("project_url" if milestone else "verify_url")),
        editable=editable,
        version=details.get("link_version", 1) if editable else None,
        updated_at=details.get("link_updated_at") if editable else None,
    )


async def search(
    session: AsyncSession, owner: str, q: str, source: Source | None, skill_id: UUID | None, page: int, limit: int
) -> EvidencePage:
    # The link to a milestone is an external text reference. Match only the person's own plan.
    query = (
        select(SkillEvidence, Skill, Milestone)
        .outerjoin(Skill, Skill.id == SkillEvidence.skill_id)
        .outerjoin(
            Milestone,
            and_(
                SkillEvidence.source == "milestone",
                cast(Milestone.id, String) == SkillEvidence.ref_id,
                Milestone.roadmap_id.in_(select(Roadmap.id).where(Roadmap.user_id == owner)),
            ),
        )
        .where(SkillEvidence.user_id == owner)
    )
    if source:
        query = query.where(SkillEvidence.source == source)
    if skill_id:
        query = query.where(SkillEvidence.skill_id == skill_id)
    if q.strip():
        query = query.where(has_words(q, Skill.name_fa, Skill.name_en, Milestone.title) if search_words(q) else false())
    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    rows = await session.execute(
        query.order_by(SkillEvidence.created_at.desc(), SkillEvidence.id.desc()).offset((page - 1) * limit).limit(limit)
    )
    available = await session.scalars(
        select(Skill)
        .where(Skill.id.in_(select(SkillEvidence.skill_id).where(SkillEvidence.user_id == owner)))
        .order_by(Skill.name_fa, Skill.id)
    )
    return EvidencePage(
        items=[_entry(e, s, m) for e, s, m in rows],
        skills=[EvidenceSkill(id=skill.id, name_fa=skill.name_fa, name_en=skill.name_en) for skill in available],
        total=total or 0,
        page=page,
        limit=limit,
    )


async def replace_link(session: AsyncSession, owner: str, entry_id: UUID, change: ProjectLink) -> HistoryEntry:
    # Follow the same lock order as completion and reopening. Never trust a submitted milestone ID.
    milestone = await session.scalar(
        select(Milestone)
        .join(Roadmap, Roadmap.id == Milestone.roadmap_id)
        .join(SkillEvidence, cast(Milestone.id, String) == SkillEvidence.ref_id)
        .where(
            Roadmap.user_id == owner,
            SkillEvidence.user_id == owner,
            SkillEvidence.source == "milestone",
            SkillEvidence.id == entry_id,
            Milestone.status == "completed",
        )
        .with_for_update(of=Roadmap)
    )
    if milestone is None:
        raise not_found("evidence")
    rows = (
        await session.scalars(
            select(SkillEvidence)
            .where(
                SkillEvidence.user_id == owner,
                SkillEvidence.ref_id == str(milestone.id),
                SkillEvidence.source == "milestone",
            )
            .order_by(SkillEvidence.id)
            .with_for_update()
        )
    ).all()
    selected = next((row for row in rows if row.id == entry_id), None)
    if selected is None:
        raise not_found("evidence")
    old = selected.details.get("project_url")
    url = str(change.url)
    version = selected.details.get("link_version", 1)
    skill = await session.get(Skill, selected.skill_id) if selected.skill_id else None
    if version == change.version + 1 and old == url:
        return _entry(selected, skill, milestone)
    if version != change.version or any(
        row.details.get("project_url") != old or row.details.get("link_version", 1) != version for row in rows
    ):
        raise Problem(409, "evidence-changed", "This evidence changed. Reload the latest version before editing.")
    if old == url:
        return _entry(selected, skill, milestone)
    now = datetime.now(UTC)
    for row in rows:
        row.details = {
            **row.details,
            "project_url": url,
            "link_version": version + 1,
            "link_updated_at": now.isoformat(),
        }
    projects = select(PracticeProject.id).where(PracticeProject.milestone_id == milestone.id)
    await session.execute(
        update(ProjectEvidence)
        .where(
            ProjectEvidence.user_id == owner,
            ProjectEvidence.practice_project_id.in_(projects),
            ProjectEvidence.portfolio_url == old,
            ProjectEvidence.evidence_type == "portfolio",
        )
        .values(portfolio_url=url, updated_at=now)
    )
    if old:
        await session.execute(
            update(PracticeProject)
            .where(PracticeProject.milestone_id == milestone.id, PracticeProject.result_url == old)
            .values(result_url=url, updated_at=now)
        )
    return _entry(selected, skill, milestone)
