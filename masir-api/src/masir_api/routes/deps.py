"""Who may call what. Each alias is a scope of the manifest; staff scopes are granted by Core to staff only."""

from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.core_auth import Principal, require_person
from masir_api.database import get_session
from masir_api.services import rate_limit


def _person(scope: str, *, human_only: bool = False) -> Callable[..., Awaitable[Principal]]:
    """``require_person``, and at most so many changes a minute by one person."""
    allowed = require_person(scope, human_only=human_only)

    async def dependency(request: Request, who: Annotated[Principal, Depends(allowed)]) -> Principal:
        if request.method != "GET":
            await rate_limit.allow("writes", who.sub, rate_limit.WRITES)
        return who

    dependency.scope, dependency.human_only = scope, human_only  # type: ignore[attr-defined]  # the tools read them
    return dependency


Session = Annotated[AsyncSession, Depends(get_session)]

RolesReader = Annotated[Principal, Depends(_person("masir.roles:read"))]
GoalsReader = Annotated[Principal, Depends(_person("masir.goals:read"))]
GoalsWriter = Annotated[Principal, Depends(_person("masir.goals:write"))]
# the same scopes for things a person decides for themselves: an agent gets 403
GoalsReaderHuman = Annotated[Principal, Depends(_person("masir.goals:read", human_only=True))]
GoalsWriterHuman = Annotated[Principal, Depends(_person("masir.goals:write", human_only=True))]
ResourcesWriter = Annotated[Principal, Depends(_person("masir.resources:write", human_only=True))]
SettingsWriter = Annotated[Principal, Depends(_person("masir.settings:write", human_only=True))]
OrgReader = Annotated[Principal, Depends(_person("masir.org:read", human_only=True))]
OpsReader = Annotated[Principal, Depends(_person("masir.ops:read", human_only=True))]
OpsWriter = Annotated[Principal, Depends(_person("masir.ops:write", human_only=True))]
