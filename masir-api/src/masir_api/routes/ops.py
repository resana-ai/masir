"""Staff pages. Core grants the ``masir.ops`` scopes to Resana staff only."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query

from masir_api.routes.deps import OpsReader, OpsWriter, Session
from masir_api.schemas.course import SourceState, SourceSwitch
from masir_api.schemas.ops import (
    BrokenLinkReportItem,
    CounterfactualAuditLog,
    DemandRefreshResponse,
    ResolveReportRequest,
    ResolveReportResponse,
)
from masir_api.services import course_sync, market_service, ops_service
from masir_api.services.outbox import record

router = APIRouter(prefix="/api/v1/ops", tags=["operator"])


@router.get("/reports/broken-links")
async def list_broken_link_reports(
    who: OpsReader,
    session: Session,
    status: Annotated[Literal["pending", "resolved", "all"], Query(alias="status_filter")] = "pending",
) -> list[BrokenLinkReportItem]:
    return await ops_service.broken_links(session, status)


@router.post("/reports/broken-links/{report_id}/resolve")
async def resolve_broken_link_report(
    report_id: UUID, request: ResolveReportRequest, who: OpsWriter, session: Session
) -> ResolveReportResponse:
    result = await ops_service.resolve(session, report_id, who.sub, request)
    record(session, who.sub, "ops.report_resolved", str(report_id))
    await session.commit()
    return result


@router.get("/audits/counterfactual")
async def list_counterfactual_audits(who: OpsReader, session: Session) -> list[CounterfactualAuditLog]:
    return await ops_service.audits(session)


@router.post("/audits/run")
async def run_counterfactual_audit(who: OpsWriter, session: Session) -> CounterfactualAuditLog:
    result = await ops_service.run_audit(session, who.sub)
    await session.commit()
    return result


@router.post("/demand/{role_id}/recompute")
async def recompute_demand(role_id: UUID, who: OpsWriter, session: Session) -> DemandRefreshResponse:
    """Read Resana's job postings again for one role. The worker does this daily for all of them."""
    snapshot = await market_service.refresh(session, role_id)
    await session.commit()
    return DemandRefreshResponse(
        role_id=role_id,
        sample_size=snapshot.sample_size,
        insufficient_data=snapshot.sample_size < market_service.THRESHOLD,
        computed_at=snapshot.computed_at,
    )


@router.get("/sources")
async def list_course_sources(who: OpsReader, session: Session) -> list[SourceState]:
    return await course_sync.states(session)


@router.put("/sources/{key}")
async def switch_course_source(key: str, request: SourceSwitch, who: OpsWriter, session: Session) -> list[SourceState]:
    """On: the worker reads it within a few minutes, then daily. Off: it stops, also in the middle of a reading."""
    await course_sync.switch(session, key, request.enabled)
    record(session, who.sub, "ops.course_source_switched", f"{key}:{'on' if request.enabled else 'off'}")
    await session.commit()
    return await course_sync.states(session)
