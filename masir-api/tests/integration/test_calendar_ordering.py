"""Real PostgreSQL ordering of concurrent requests from two tabs."""

import asyncio

import httpx
import pytest
from sqlalchemy import text

from masir_api.database import session_scope
from masir_api.services.ical_service import rotate_feed
from tests.support import auth

PATH = "/api/v1/me/calendar-feed"
WAITING = text(
    "SELECT EXISTS (SELECT 1 FROM pg_locks WHERE NOT granted AND pg_backend_pid() = ANY(pg_blocking_pids(pid)))"
)


@pytest.mark.parametrize("replace_existing", [False, True])
async def test_revoke_waits_for_the_same_person_only(client: httpx.AsyncClient, replace_existing: bool) -> None:
    if replace_existing:
        assert (await client.post(PATH, headers=auth())).status_code == 201
    async with session_scope() as db:
        issued = await rotate_feed(db, "sara")
        revoke = asyncio.create_task(client.delete(PATH, headers=auth()))
        try:
            async with asyncio.timeout(4):
                while not revoke.done() and not await db.scalar(WAITING):
                    await asyncio.sleep(0.01)
                assert not revoke.done(), "revocation acknowledged before issuance finished"
                other = await client.post(PATH, headers=auth("mina"))
                assert other.status_code == 201
                assert not revoke.done()
        finally:
            await db.commit()
            result = await asyncio.wait_for(revoke, 4)
    assert result.status_code == 204
    assert (await client.get(f"/api/v1/calendar/feed/{issued}.ics")).status_code == 401
    assert (await client.get(other.json()["url"])).status_code == 200
