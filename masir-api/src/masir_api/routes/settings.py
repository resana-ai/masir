"""Reminder settings, and which other Resana products Masir may use as a source."""

import zoneinfo
from datetime import datetime
from typing import Annotated, Literal, get_args
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.errors import Problem
from masir_api.models import Connection, Skill, SkillEvidence
from masir_api.routes.deps import GoalsReaderHuman, GoalsWriterHuman, Session, SettingsWriter
from masir_api.schemas.neighbours import Evidence, EvidencePage, HistoryEntry, ProjectLink, Source
from masir_api.schemas.notification import NudgeSettingsResponse, NudgeSettingsUpdateRequest
from masir_api.services import evidence as history
from masir_api.services.anti_spam_service import AntiSpamService, backoff_mode
from masir_api.workers.nudge_worker import notification_settings

router = APIRouter(prefix="/api/v1/me", tags=["settings"])

Kind = Literal["tavan", "tajrobe", "sohbat", "jaryan"]
KINDS: tuple[Kind, ...] = get_args(Kind)
SOURCES: dict[str, Source] = {
    "tavan": "tavan_badge",
    "tajrobe": "tajrobe_session",
    "sohbat": "sohbat_practice",
    "jaryan": "jaryan_match",
}


async def _view(session: AsyncSession, user_id: str) -> NudgeSettingsResponse:
    settings = await notification_settings(session, user_id)
    state = await AntiSpamService(session).get_state(user_id)
    await session.commit()
    fields = {
        name: getattr(settings, name)
        for name in NudgeSettingsResponse.model_fields
        if name not in {"is_paused", "consecutive_unresponded", "backoff_mode"}
    }
    return NudgeSettingsResponse(
        **fields,
        is_paused=state.is_paused,
        consecutive_unresponded=state.consecutive_unresponded,
        backoff_mode=backoff_mode(state.consecutive_unresponded).value,
    )


@router.get("/settings/notifications")
async def get_notification_settings(who: GoalsReaderHuman, session: Session) -> NudgeSettingsResponse:
    return await _view(session, who.sub)


@router.put("/settings/notifications")
async def update_notification_settings(
    request: NudgeSettingsUpdateRequest, who: SettingsWriter, session: Session
) -> NudgeSettingsResponse:
    changes = request.model_dump(exclude_none=True)
    paused = changes.pop("is_paused", None)
    if (zone := changes.get("timezone")) and zone not in zoneinfo.available_timezones():
        raise Problem(422, "validation-error", f"Unknown time zone: {zone}")
    settings = await notification_settings(session, who.sub)
    for field, value in changes.items():
        setattr(settings, field, value)
    service = AntiSpamService(session)
    if paused is not None:
        await service.set_pause(who.sub, paused)
    await service.record_user_response(who.sub)
    return await _view(session, who.sub)


@router.post("/settings/notifications/pause")
async def pause_notifications(who: SettingsWriter, session: Session) -> NudgeSettingsResponse:
    await AntiSpamService(session).set_pause(who.sub, True)
    return await _view(session, who.sub)


@router.post("/settings/notifications/resume")
async def resume_notifications(who: SettingsWriter, session: Session) -> NudgeSettingsResponse:
    await AntiSpamService(session).set_pause(who.sub, False)
    return await _view(session, who.sub)


class ConnectionState(BaseModel):
    kind: Kind
    enabled: bool
    updated_at: datetime | None = None


class ConnectionUpdate(BaseModel):
    enabled: bool


@router.get("/connections")
async def list_connections(who: GoalsReaderHuman, session: Session) -> list[ConnectionState]:
    rows = await session.scalars(select(Connection).where(Connection.user_id == who.sub))
    found = {row.kind: row for row in rows.all()}
    return [
        ConnectionState(kind=kind, enabled=found[kind].enabled, updated_at=found[kind].updated_at)
        if kind in found
        else ConnectionState(kind=kind, enabled=False)
        for kind in KINDS
    ]


@router.put("/connections/{kind}")
async def set_connection(
    kind: Kind, request: ConnectionUpdate, who: SettingsWriter, session: Session
) -> ConnectionState:
    """Off by default. Turning one off also deletes what it brought in."""
    row = await session.scalar(
        insert(Connection)
        .values(user_id=who.sub, kind=kind, enabled=request.enabled)
        .on_conflict_do_update(
            index_elements=["user_id", "kind"],
            set_={"enabled": request.enabled, "updated_at": datetime.now().astimezone()},
        )
        .returning(Connection)
        .execution_options(populate_existing=True)
    )
    if not request.enabled:
        evidence = await session.scalars(
            select(SkillEvidence).where(SkillEvidence.user_id == who.sub, SkillEvidence.source == SOURCES[kind])
        )
        for item in evidence.all():
            await session.delete(item)
    await session.commit()
    return ConnectionState(kind=kind, enabled=request.enabled, updated_at=row.updated_at if row else None)


@router.get("/evidence")
async def list_evidence(who: GoalsReaderHuman, session: Session) -> list[Evidence]:
    """What the connected products and finished milestones told Masir, newest first."""
    rows = await session.execute(
        select(SkillEvidence, Skill)
        .outerjoin(Skill, Skill.id == SkillEvidence.skill_id)
        .where(SkillEvidence.user_id == who.sub)
        .order_by(SkillEvidence.created_at.desc())
        .limit(500)
    )
    return [
        Evidence(
            id=item.id,
            source=item.source,
            received_at=item.created_at,
            skill_name_fa=skill.name_fa if skill else None,
            skill_name_en=skill.name_en if skill else None,
            level=item.level,
            url=(item.details or {}).get("verify_url"),
        )
        for item, skill in rows
    ]


@router.get("/evidence/history")
async def evidence_history(
    who: GoalsReaderHuman,
    session: Session,
    q: Annotated[str, Query(max_length=160)] = "",
    source: Source | None = None,
    skill_id: UUID | None = None,
    page: Annotated[int, Query(ge=1, le=1000000)] = 1,
    limit: Annotated[int, Query(ge=1, le=50)] = 15,
) -> EvidencePage:
    """Search this person's entire evidence history by milestone title, skill and source."""
    return await history.search(session, who.sub, q, source, skill_id, page, limit)


@router.put("/evidence/{entry_id}/link")
async def replace_evidence_link(
    entry_id: UUID, request: ProjectLink, who: GoalsWriterHuman, session: Session
) -> HistoryEntry:
    """Correct an owned project link. Credentials from connected issuers cannot be edited."""
    entry = await history.replace_link(session, who.sub, entry_id, request)
    await session.commit()
    return entry
