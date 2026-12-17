"""The signed-in person: who they are, where they work and what they may do here."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from masir_api.core import get_core
from masir_api.core_auth import Principal, require_person
from masir_api.core_client import CoreError

router = APIRouter(prefix="/api/v1/me", tags=["account"])


class Workspace(BaseModel):
    id: str
    name: str


class MeResponse(BaseModel):
    id: str
    name: str
    org_id: str | None  # the chosen organisation if the person belongs to it, else their first
    orgs: list[Workspace]
    is_org_admin: bool  # of ``org_id``, as Core answers now
    is_staff: bool


@router.get("")
async def get_me(who: Annotated[Principal, Depends(require_person("masir.goals:read", human_only=True))]) -> MeResponse:
    core = get_core()
    user = await core.user(who.sub)
    orgs = [Workspace(id=str(o["id"]), name=str(o["name"])) for o in user.get("orgs") or []]
    chosen = next((o.id for o in orgs if o.id == who.org_id), orgs[0].id if orgs else None)
    admin = False
    if chosen:
        try:
            admin = await core.relation(org_id=chosen, user_id=who.sub, relation="admin")
        except CoreError as exc:
            if exc.code != "org_not_installed":
                raise
    return MeResponse(
        id=who.sub,
        name=str(user.get("name") or who.name or ""),
        org_id=chosen,
        orgs=orgs,
        is_org_admin=admin,
        is_staff="masir.ops:write" in who.scopes,
    )
