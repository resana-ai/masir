"""A withdrawal cannot erase someone else's evidence or be reversed by a delayed issue."""

import asyncio

import httpx
import pytest
from sqlalchemy import select

from masir_api.core_client import CoreError
from masir_api.database import session_scope
from masir_api.events.handlers import handle
from masir_api.models import ProcessedEvent, SkillEvidence
from tests.integration.test_privacy import event
from tests.support import auth

ISSUE = "tavan.badge.issued"
REVOKE = "tavan.badge.revoked"
PATH = "/api/v1/me/connections/tavan"


async def connect(client: httpx.AsyncClient, owner: str) -> None:
    response = await client.put(PATH, json={"enabled": True}, headers=auth(owner))
    assert response.status_code == 200


async def badges() -> set[tuple[str, str]]:
    async with session_scope() as db:
        rows = (await db.scalars(select(SkillEvidence).where(SkillEvidence.source == "tavan_badge"))).all()
        assert all(row.skill_id is None and row.level is None for row in rows)
        return {(row.user_id, row.ref_id) for row in rows}


def issue(user: str, key: str) -> dict[str, object]:
    return event(ISSUE, user_id=user, badge_id=key, achievement_id="a", level="proficient")


async def test_revoke_removes_only_owned_evidence_and_blocks_stale_replay(client: httpx.AsyncClient) -> None:
    for user in ("sara", "mina"):
        await connect(client, user)
        await handle(issue(user, "b1"))
    await handle(issue("sara", "b2"))
    revoke = event(REVOKE, user_id="sara", badge_id="b1")
    assert await handle(revoke)
    assert not await handle(revoke)
    assert await badges() == {("sara", "b2"), ("mina", "b1")}
    await handle(issue("sara", "b1"))
    assert await badges() == {("sara", "b2"), ("mina", "b1")}


async def test_out_of_order_withdrawal_and_erasure(client: httpx.AsyncClient) -> None:
    for user in ("sara", "mina"):
        await connect(client, user)
        await handle(event(REVOKE, user_id=user, badge_id="unseen"))
        await handle(issue(user, "unseen"))
    assert await badges() == set()
    await handle(event("core.user.deleted", user_id="sara"))
    async with session_scope() as db:
        receipts = await db.scalars(select(ProcessedEvent.event_id).where(ProcessedEvent.type == REVOKE))
        saved = list(receipts)
    assert len(saved) == 3  # two broker IDs plus one pseudonymous replay marker
    assert not any("unseen" in key or "mina" in key or "sara" in key for key in saved)
    await handle(issue("mina", "unseen"))
    assert await badges() == set()


@pytest.mark.parametrize("invalid", [None, True, "", 7, "bad/id"])
async def test_badge_ids_and_owners_are_required(client: httpx.AsyncClient, invalid: object) -> None:
    await connect(client, "sara")
    await handle(issue("sara", "b1"))
    for kind in (ISSUE, REVOKE):
        for data in ({"badge_id": invalid, "user_id": "sara"}, {"badge_id": "b1", "user_id": invalid}):
            with pytest.raises((ValueError, CoreError)):
                await handle(event(kind, **data))
    assert await badges() == {("sara", "b1")}


async def test_concurrent_issue_and_withdrawal_end_with_no_evidence(client: httpx.AsyncClient) -> None:
    await connect(client, "sara")
    await asyncio.gather(handle(issue("sara", "b1")), handle(event(REVOKE, user_id="sara", badge_id="b1")))
    assert await badges() == set()


async def test_issue_racing_disconnection_cannot_leak_into_disabled_history(client: httpx.AsyncClient) -> None:
    await connect(client, "sara")
    off, _ = await asyncio.gather(
        client.put(PATH, json={"enabled": False}, headers=auth()),
        handle(issue("sara", "b1")),
    )
    assert off.status_code == 200
    assert await badges() == set()


@pytest.mark.parametrize("kind", [ISSUE, REVOKE])
async def test_tenant_aware_badges_require_matching_owner_fields(client: httpx.AsyncClient, kind: str) -> None:
    await connect(client, "sara")
    valid = {"tenantid": "personal:sara", "subject": "sara"}
    if kind == REVOKE:
        await handle(issue("sara", "b1") | valid)
    before = await badges()
    for override in ({"subject": "mina"}, {"tenantid": "personal:mina"}, {"tenantid": None}, {"subject": None}):
        message = issue("sara", "b1") | valid | override | {"type": kind}
        with pytest.raises(CoreError, match="conflicting badge owner"):
            await handle(message)
        assert await badges() == before
    assert await handle(issue("sara", "b1") | valid | {"type": kind})
    assert await badges() == ({("sara", "b1")} if kind == ISSUE else set())
