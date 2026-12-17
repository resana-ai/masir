"""What Masir does with events of Core and other products. Each handler runs inside the transaction that also
records the event id, and is safe to run again."""

from collections.abc import Awaitable, Callable
from hashlib import sha256
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.core import get_core
from masir_api.core_client import PRODUCT, CoreError, path_id
from masir_api.database import session_scope
from masir_api.events import topic_of
from masir_api.models import CohortMember, Connection, ProcessedEvent, SkillEvidence
from masir_api.services.privacy_service import erase_person, export_person, revocation_prefix
from masir_api.services.quota_service import lock_person, pause_extra_goals

Data = dict[str, Any]
Handler = Callable[[AsyncSession, Data], Awaitable[None]]


def _user_id(data: Data) -> str:
    value = data.get("user_id")
    if not isinstance(value, str):
        raise CoreError(422, "invalid user_id", "invalid_identifier")
    path_id("user_id", value)
    return value


async def data_request(session: AsyncSession, data: Data) -> None:
    """Export or delete what Masir holds about a person, then tell Core."""
    products = data.get("products", [PRODUCT])
    if not isinstance(products, list) or PRODUCT not in products:
        return
    # Validate the original request before a missing ID becomes the string "None".
    path_id("dsr_id", data.get("dsr_id"))
    subject = data.get("subject")
    if not isinstance(subject, dict):
        raise CoreError(422, "invalid data request subject", "invalid_subject")
    user_id = _user_id(subject) if "user_id" in subject else None
    if data.get("kind") not in ("delete", "access"):
        raise ValueError("unknown data request kind")
    core = get_core()
    request_id = data["dsr_id"]
    if not user_id:  # Masir keeps no e-mail address or phone number to search by
        await core.dsr_result(dsr_id=request_id, summary={"records": 0, "reason": "no_account"})
    elif data["kind"] == "delete":
        removed = await erase_person(session, user_id)
        await core.dsr_result(dsr_id=request_id, summary={"deleted": removed})
    else:
        export = await export_person(session, user_id)
        counts = {name: len(rows) for name, rows in export["data"].items() if rows}
        # Core puts each product's summary into the file it hands the person, so the data itself goes there
        summary = {"records": counts, "export": export} if counts else {"records": 0}
        await core.dsr_result(dsr_id=request_id, summary=summary)


async def user_deleted(session: AsyncSession, data: Data) -> None:
    await erase_person(session, _user_id(data))


async def consent_revoked(session: AsyncSession, data: Data) -> None:
    """The person withdrew the sharing in their Resana account: stop showing them to the organisation."""
    await session.execute(
        update(CohortMember)
        .where(CohortMember.grant_id == str(data["grant_id"]))
        .values(share_level="aggregate_only", consented_at=None, grant_id=None)
    )


async def entitlement_changed(session: AsyncSession, data: Data) -> None:
    if data.get("product") == PRODUCT:
        await pause_extra_goals(session, str(data["org_id"]))


async def _connected(session: AsyncSession, user_id: str, kind: str) -> bool:
    # Disconnect updates this same row before deleting the evidence. Never import after that delete.
    await lock_person(session, user_id)
    return bool(
        await session.scalar(
            select(Connection.enabled).where(Connection.user_id == user_id, Connection.kind == kind).with_for_update()
        )
    )


async def _witness(session: AsyncSession, user_id: str, source: str, ref_id: str, details: Data) -> None:
    """The event names no skill, so this is kept as proof beside the skills and raises no level."""
    await session.execute(
        insert(SkillEvidence)
        .values(user_id=user_id, source=source, ref_id=ref_id, details=details)
        .on_conflict_do_nothing(constraint="uq_skill_evidence")
    )


async def _connected_badge(session: AsyncSession, data: Data) -> tuple[str, str, str] | None:
    badge_id = data.get("badge_id")
    if not isinstance(badge_id, str):
        raise CoreError(422, "invalid badge_id", "invalid_identifier")
    path_id("badge_id", badge_id)
    user_id = _user_id(data)
    if not await _connected(session, user_id, "tavan"):
        return None
    marker = revocation_prefix(user_id) + sha256(badge_id.encode()).hexdigest()
    return user_id, badge_id, marker


async def badge_issued(session: AsyncSession, data: Data) -> None:
    badge = await _connected_badge(session, data)
    if badge is None:
        return
    user_id, badge_id, marker = badge
    if await session.get(ProcessedEvent, marker) is not None:
        return
    details = {key: data.get(key) for key in ("achievement_id", "level", "verify_url")}
    await _witness(session, user_id, "tavan_badge", badge_id, details)


async def badge_revoked(session: AsyncSession, data: Data) -> None:
    badge = await _connected_badge(session, data)
    if badge is None:
        return
    user_id, badge_id, marker = badge
    # Broker redelivery is deduplicated by event ID. A delayed issue may have a different ID.
    # Keep a second, hash-only marker for the same 90-day replay window, removed on erasure.
    await session.execute(
        insert(ProcessedEvent).values(event_id=marker, type="tavan.badge.revoked").on_conflict_do_nothing()
    )
    await session.execute(
        delete(SkillEvidence).where(
            SkillEvidence.user_id == user_id,
            SkillEvidence.source == "tavan_badge",
            SkillEvidence.ref_id == badge_id,
        )
    )


async def session_completed(session: AsyncSession, data: Data) -> None:
    if await _connected(session, str(data["user_id"]), "tajrobe"):
        details = {"starts_at": data.get("starts_at")}
        await _witness(session, str(data["user_id"]), "tajrobe_session", str(data["session_id"]), details)


async def practice_completed(session: AsyncSession, data: Data) -> None:
    if await _connected(session, str(data["user_id"]), "sohbat"):
        details = {key: data.get(key) for key in ("mode", "language", "duration_sec")}
        await _witness(session, str(data["user_id"]), "sohbat_practice", str(data["session_id"]), details)


async def alert_matched(session: AsyncSession, data: Data) -> None:
    """Kept only to count: one opening found by several alerts counts once."""
    if await _connected(session, str(data["user_id"]), "jaryan"):
        await _witness(session, str(data["user_id"]), "jaryan_match", str(data["job_id"]), {})


HANDLERS: dict[str, Handler] = {
    "core.dsr.requested": data_request,
    "core.user.deleted": user_deleted,
    "core.consent.revoked": consent_revoked,
    "core.entitlement.changed": entitlement_changed,
    "tavan.badge.issued": badge_issued,
    "tavan.badge.revoked": badge_revoked,
    "tajrobe.session.completed": session_completed,
    "sohbat.practice.completed": practice_completed,
    "jaryan.alert.matched": alert_matched,
}
TOPICS = sorted({topic_of(name) for name in HANDLERS})


async def handle(event: dict[str, Any]) -> bool:
    """Apply one event once. ``False`` when there was nothing to do."""
    handler = HANDLERS.get(event["type"])
    if handler is None:
        return False
    async with session_scope() as session:
        fresh = await session.scalar(
            insert(ProcessedEvent)
            .values(event_id=event["id"], type=event["type"])
            .on_conflict_do_nothing()
            .returning(ProcessedEvent.event_id)
        )
        if fresh is None:
            return False
        data = event.get("data") or {}
        # A personal Tavan envelope repeats the holder in three places. Older
        # events without tenantid use data.user_id and a non-identifying subject.
        if event["type"] in {"tavan.badge.issued", "tavan.badge.revoked"} and "tenantid" in event:
            if not isinstance(data, dict):
                raise CoreError(422, "invalid badge payload", "invalid_subject")
            owner = _user_id(data)
            if event["tenantid"] != f"personal:{owner}" or event.get("subject") != owner:
                raise CoreError(422, "conflicting badge owner", "invalid_subject")
        await handler(session, data)
        await session.commit()
    return True
