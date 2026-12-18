"""Requests a minute, counted in the database so that every replica sees the same number."""

import hashlib
import time

from sqlalchemy.dialects.postgresql import insert

from masir_api.database import session_scope
from masir_api.errors import Problem
from masir_api.models import RequestCount

WRITES = 60  # changes by one person
SLOW = 10  # the model of Core, and codes that somebody could guess
ORGANISATION = 300  # requests of all admins of one organisation together
ORGANISATION_ROADMAPS = 120


def this_minute() -> int:
    return int(time.time() // 60)


async def allow(name: str, who: str, limit: int, slug: str = "too-many-requests") -> None:
    """Count one request, or refuse it with 429 until the next minute. Its own transaction: a failed request counts too."""
    key = hashlib.sha256(f"{name}:{who}".encode()).hexdigest()
    row = insert(RequestCount).values(key=key, minute=this_minute(), count=1)
    async with session_scope() as session:
        count = await session.scalar(
            row.on_conflict_do_update(
                index_elements=[RequestCount.key, RequestCount.minute], set_={"count": RequestCount.count + 1}
            ).returning(RequestCount.count)
        )
        await session.commit()
    if (count or 0) > limit:
        raise Problem(429, slug, "Too many requests; please wait a minute", limit=limit)
