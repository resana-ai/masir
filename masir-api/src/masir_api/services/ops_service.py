"""Work of Resana staff: broken links and the neutrality audit of the ranking."""

from datetime import UTC, datetime
from uuid import UUID

from planner.catalog.ranking import NeutralResourceRanker, UserRankingPreferences
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.errors import not_found
from masir_api.models import LearningResource, OpsLog, ResourceSkillTag, UserResourceAction
from masir_api.schemas.ops import (
    BrokenLinkReportItem,
    CounterfactualAuditLog,
    ResolveReportRequest,
    ResolveReportResponse,
)
from masir_api.services.catalog import candidate

RESOLVED = "resource.report_resolved"
AUDIT = "ranking.neutrality_audit"


async def broken_links(session: AsyncSession, status: str) -> list[BrokenLinkReportItem]:
    """Reports never name the person who made them."""
    items = []
    if status in {"pending", "all"}:
        rows = await session.execute(
            select(UserResourceAction, LearningResource)
            .join(LearningResource, LearningResource.id == UserResourceAction.resource_id)
            .where(UserResourceAction.reported_broken.is_(True))
            .order_by(UserResourceAction.updated_at.desc())
            .limit(200)
        )
        items += [
            BrokenLinkReportItem(
                id=action.id,
                resource_id=resource.id,
                resource_title=resource.title,
                resource_url=resource.url,
                resource_status=resource.status,
                reported_at=action.updated_at,
                status="pending",
                notes=action.broken_reason,
            )
            for action, resource in rows.all()
        ]
    if status in {"resolved", "all"}:
        logs = await session.scalars(
            select(OpsLog).where(OpsLog.action == RESOLVED).order_by(OpsLog.created_at.desc()).limit(200)
        )
        items += [BrokenLinkReportItem(status="resolved", **log.details) for log in logs.all()]
    return items


async def resolve(
    session: AsyncSession, report_id: UUID, staff: str, request: ResolveReportRequest
) -> ResolveReportResponse:
    """One decision closes every open report of the same resource. The caller commits."""
    action = await session.scalar(
        select(UserResourceAction).where(
            UserResourceAction.id == report_id, UserResourceAction.reported_broken.is_(True)
        )
    )
    if action is None:
        raise not_found("report")
    resource = await session.get_one(LearningResource, action.resource_id, with_for_update=True)
    reported_at = action.updated_at
    if request.new_url:
        resource.url = str(request.new_url)
    resource.status = "broken" if request.action == "mark_broken" else "active"
    resource.broken_reports_count = 0
    now = datetime.now(UTC)
    resource.last_checked = now
    await session.execute(
        update(UserResourceAction)
        .where(UserResourceAction.resource_id == resource.id, UserResourceAction.reported_broken.is_(True))
        .values(reported_broken=False, broken_reason=None)
    )
    session.add(
        OpsLog(
            actor=staff,
            action=RESOLVED,
            target=str(resource.id),
            details={
                "id": str(report_id),
                "resource_id": str(resource.id),
                "resource_title": resource.title,
                "resource_url": resource.url,
                "resource_status": resource.status,
                "reported_at": reported_at.isoformat(),
                "notes": f"{request.action}: {request.resolution_notes}",
            },
        )
    )
    return ResolveReportResponse(report_id=report_id, action_taken=request.action, updated_at=now)


def _audit(log: OpsLog) -> CounterfactualAuditLog:
    return CounterfactualAuditLog(id=log.id, audit_date=log.created_at, **log.details)


async def audits(session: AsyncSession) -> list[CounterfactualAuditLog]:
    logs = await session.scalars(
        select(OpsLog).where(OpsLog.action == AUDIT).order_by(OpsLog.created_at.desc()).limit(100)
    )
    return [_audit(log) for log in logs.all()]


async def run_audit(session: AsyncSession, staff: str) -> CounterfactualAuditLog:
    """Rank every skill's resources twice, the second time with the affiliate flag of each one reversed.

    Any difference in order means commission influences what people see.
    """
    rows = await session.execute(
        select(ResourceSkillTag.skill_id, ResourceSkillTag.relevance_score, LearningResource)
        .join(LearningResource, LearningResource.id == ResourceSkillTag.resource_id)
        .where(LearningResource.status == "active")
        .order_by(LearningResource.id)
    )
    by_skill: dict[UUID, list[tuple[LearningResource, float]]] = {}
    for skill_id, relevance, resource in rows.all():
        by_skill.setdefault(skill_id, []).append((resource, relevance))
    ranker, violations = NeutralResourceRanker(), 0
    for found in by_skill.values():
        for language in ("fa", "en"):
            orders = [
                [
                    c.id
                    for c, _ in ranker.rank_resources(
                        [candidate(r, score, flip_affiliate=flip) for r, score in found],
                        UserRankingPreferences(preferred_language=language),
                    )
                ]
                for flip in (False, True)
            ]
            violations += orders[0] != orders[1]
    audited = {resource.id for found in by_skill.values() for resource, _ in found}
    log = OpsLog(
        actor=staff,
        action=AUDIT,
        target="catalog",
        details={
            "total_resources_audited": len(audited),
            "skills_audited": len(by_skill),
            "affiliate_bias_detected": violations > 0,
            "violations_count": violations,
            "passed_neutrality_check": violations == 0 if audited else None,
        },
    )
    session.add(log)
    await session.flush()
    return _audit(log)
