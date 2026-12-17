"""The person's own data: take a copy, or delete it."""

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from masir_api.routes.deps import GoalsReaderHuman, Session, SettingsWriter
from masir_api.services.outbox import record
from masir_api.services.privacy_service import erase_person, export_person

router = APIRouter(prefix="/api/v1/me", tags=["privacy"])


class ErasureResponse(BaseModel):
    status: str = "deleted"
    deleted: dict[str, int]


@router.get("/export")
async def export_my_data(who: GoalsReaderHuman, session: Session) -> dict[str, Any]:
    return await export_person(session, who.sub)


@router.delete("")
async def delete_my_data(who: SettingsWriter, session: Session) -> ErasureResponse:
    """Deletes everything Masir holds about the person, at once. The Resana account itself stays."""
    deleted = await erase_person(session, who.sub)
    record(session, who.sub, "data.erased", who.sub)
    await session.commit()
    return ErasureResponse(deleted=deleted)
