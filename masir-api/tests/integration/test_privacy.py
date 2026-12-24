"""A person's copy and deletion of their data, from Masir and from Core's requests, plus the other events."""

import json

import httpx
import pytest
from sqlalchemy import func, select

from masir_api.core_client import CoreError
from masir_api.database import session_scope
from masir_api.events import make_event
from masir_api.events.handlers import HANDLERS, TOPICS, handle
from masir_api.models import CohortMember, Goal, OpsLog, ProcessedEvent, SkillEvidence
from masir_api.services.privacy_service import personal_tables
from masir_api.workers.consumer import process
from masir_api.workers.relay import send_withdrawals
from tests.support import STAFF_SCOPES, Catalogue, FakeCore, auth, manifest, new_goal, new_roadmap, rate, week


def event(type_: str, **data: object) -> dict[str, object]:
    """As another product publishes it: Masir's own ``make_event`` only makes Masir's events."""
    return make_event("masir.a.b", subject="x", data=data, source="https://core.test") | {"type": type_}


async def rows(person: str) -> dict[str, int]:
    async with session_scope() as session:
        found = {
            table.name: await session.scalar(select(func.count()).select_from(table).where(table.c.user_id == person))
            for table in personal_tables()
        }
    return {name: count for name, count in found.items() if count}


@pytest.fixture
async def people(client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue) -> None:
    """Sara and Omid have used every part of Masir."""
    core.relations["org-1", "boss"] = "admin"
    cohort = (await client.post("/api/v1/org/cohorts", json={"name": "Class"}, headers=auth("boss", org="org-1"))).json()
    for person in ("sara", "omid"):
        goal = await new_goal(client, catalogue, person)
        await rate(client, {catalogue.skills["SQL"]: 1}, person)
        roadmap = await new_roadmap(client, goal, person)
        first = roadmap["milestones"][0]["id"]
        url = f"/api/v1/roadmaps/{roadmap['id']}/milestones/{first}/complete"
        await client.post(url, json={"project_url": "https://example.com/p"}, headers=auth(person))
        await client.get(f"/api/v1/weekly-plans/{week()}", headers=auth(person))
        busy = {"capacity_percentage": 50, "reason": "exams"}
        await client.post(f"/api/v1/weekly-plans/{week(1)}/busy", json=busy, headers=auth(person))
        resource = catalogue.resources["SQL"]
        await client.post(f"/api/v1/resources/{resource}/save", json={"is_saved": True}, headers=auth(person))
        await client.get("/api/v1/me/settings/notifications", headers=auth(person))
        await client.put("/api/v1/me/connections/tavan", json={"enabled": True}, headers=auth(person))
        await client.post("/api/v1/me/calendar-feed", headers=auth(person))
        code = {"code": cohort["join_code"], "share_level": "individual"}
        await client.post("/api/v1/org/join", json=code, headers=auth(person))


async def test_data_export_auth_required(client: httpx.AsyncClient) -> None:
    assert (await client.get("/api/v1/me/export")).status_code == 401


async def test_data_export_complete_archive(client: httpx.AsyncClient, people: None) -> None:
    response = await client.get("/api/v1/me/export", headers=auth())
    archive = response.json()
    assert (archive["format"], archive["user_id"]) == ("masir-export/1", "sara")
    filled = {name for name, items in archive["data"].items() if items}
    assert filled >= (await rows("sara")).keys() - {"outbox"}
    assert {"milestones", "weekly_tasks"} <= filled
    assert "omid" not in response.text
    assert "token_hash" not in response.text


async def test_person_deletes_their_data_at_once(client: httpx.AsyncClient, core: FakeCore, people: None) -> None:
    before, other = await rows("sara"), await rows("omid")
    response = await client.delete("/api/v1/me", headers=auth())
    assert response.status_code == 200
    assert response.json() == {"status": "deleted", "deleted": before}
    assert await rows("sara") == {}
    assert await rows("omid") == other
    assert await send_withdrawals() == 1
    assert ("DELETE", "/grants/grant-sara", None) in core.calls
    assert ("DELETE", "/grants/grant-omid", None) not in core.calls


@pytest.mark.parametrize("kind", ["delete", "access"])
@pytest.mark.parametrize("identifier", [None, 123])
async def test_incomplete_request_id_does_no_work(
    kind: str, identifier: object, core: FakeCore, people: None
) -> None:
    before = await rows("sara")
    calls = len(core.calls)
    with pytest.raises(CoreError, match="dsr_id"):
        await handle(event("core.dsr.requested", dsr_id=identifier, kind=kind, subject={"user_id": "sara"}))
    assert await rows("sara") == before
    assert len(core.calls) == calls


async def test_dsr_explicitly_addressed_to_no_products(core: FakeCore, people: None) -> None:
    before = await rows("sara")
    calls = len(core.calls)
    data = event("core.dsr.requested", dsr_id="dsr-1", kind="delete", subject={"user_id": "sara"}, products=[])
    await handle(data)
    assert await rows("sara") == before
    assert len(core.calls) == calls


async def test_dsr_delete(client: httpx.AsyncClient, core: FakeCore, people: None) -> None:
    before, other = await rows("sara"), await rows("omid")
    request = event("core.dsr.requested", dsr_id="dsr-1", kind="delete", subject={"user_id": "sara"}, products=["masir"])
    assert await process(json.dumps(request).encode())
    assert await rows("sara") == {}
    assert await rows("omid") == other
    [answer] = core.sent("/dsr/dsr-1/result")
    assert answer == {"status": "completed", "summary": {"deleted": before}, "export_file_id": None}
    assert not await process(json.dumps(request).encode())  # delivered twice, done once
    assert len(core.sent("/dsr/dsr-1/result")) == 1


async def test_dsr_delete_is_not_marked_done_when_core_did_not_hear(
    client: httpx.AsyncClient, core: FakeCore, people: None
) -> None:
    before = await rows("sara")
    core.status["/dsr"] = 500
    request = event("core.dsr.requested", dsr_id="dsr-1", kind="delete", subject={"user_id": "sara"})
    with pytest.raises(Exception, match="refused"):
        await process(json.dumps(request).encode(), attempts=2, pause=0)
    assert await rows("sara") == before
    core.status.clear()
    assert await process(json.dumps(request).encode())
    assert await rows("sara") == {}


async def test_dsr_access(core: FakeCore, client: httpx.AsyncClient, people: None) -> None:
    await handle(event("core.dsr.requested", dsr_id="dsr-2", kind="access", subject={"user_id": "sara"}))
    [answer] = core.sent("/dsr/dsr-2/result")
    assert answer["status"] == "completed"
    assert answer["summary"]["records"]["goals"] == 1
    export = answer["summary"]["export"]  # Core copies this into the file the person downloads
    assert (export["format"], export["user_id"]) == ("masir-export/1", "sara")
    assert len(export["data"]["goals"]) == 1
    assert "omid" not in json.dumps(export)


async def test_dsr_for_other_products_or_nobody_we_know(core: FakeCore, db: None) -> None:
    await handle(event("core.dsr.requested", dsr_id="a", kind="delete", subject={"user_id": "x"}, products=["tavan"]))
    assert core.calls == []
    await handle(event("core.dsr.requested", dsr_id="b", kind="delete", subject={"emails": ["a@example.com"]}))
    assert core.sent("/dsr/b/result")[0]["summary"] == {"records": 0, "reason": "no_account"}


async def test_incomplete_erasure_subject_keeps_person_and_allows_correction(
    core: FakeCore, people: None
) -> None:
    before = await rows("sara")
    calls = len(core.calls)
    for bad in (None, False, 123, "", "  "):
        malformed = event("core.user.deleted", user_id=bad)
        with pytest.raises((ValueError, CoreError), match="user_id"):
            await handle(malformed)
        with pytest.raises((ValueError, CoreError), match="user_id"):
            await handle(event("core.dsr.requested", dsr_id="dsr_a", kind="access", subject={"user_id": bad}))
    assert await rows("sara") == before
    assert len(core.calls) == calls
    await handle({**malformed, "data": {"user_id": "sara"}})
    assert await rows("sara") == {}


async def test_user_deleted(client: httpx.AsyncClient, people: None) -> None:
    other = await rows("omid")
    await handle(event("core.user.deleted", user_id="sara"))
    assert (await rows("sara"), await rows("omid")) == ({}, other)


async def test_staff_log_forgets_a_deleted_operator(client: httpx.AsyncClient) -> None:
    await client.post("/api/v1/ops/audits/run", headers=auth("operator", scope=STAFF_SCOPES))
    await handle(event("core.user.deleted", user_id="operator"))
    async with session_scope() as session:
        assert (await session.scalars(select(OpsLog.actor))).all() == ["erased"]


async def test_consent_revoked_stops_sharing(client: httpx.AsyncClient, people: None) -> None:
    await handle(event("core.consent.revoked", grant_id="grant-sara", user_id="sara"))
    async with session_scope() as session:
        found = await session.execute(select(CohortMember.user_id, CohortMember.share_level))
        assert dict(found.all()) == {"sara": "aggregate_only", "omid": "individual"}


async def test_plan_downgrade_pauses_the_newest_goals_and_deletes_nothing(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue
) -> None:
    core.relations["org-1", "sara"] = "member"
    core.entitlements["org-1"] = {
        "plan": "org",
        "plan_id": "masir-org",
        "plan_name": {"fa": "سازمانی", "en": "Organisation"},
        "limits": {"active_roadmaps": 2},
    }
    ids = []
    for role in (catalogue.role, catalogue.other_role):
        response = await client.post("/api/v1/goals", json={"role_id": str(role)}, headers=auth(org="org-1"))
        ids.append(response.json()["id"])
    change = {"org_id": "org-1", "product": "masir", "plan": "masir-free", "previous_plan": "masir-org"}
    await handle(event("core.entitlement.changed", **change | {"product": "tavan"}))
    await handle(event("core.entitlement.changed", **change))  # still within the limit
    assert await _statuses() == dict.fromkeys(ids, "active")
    core.entitlements["org-1"]["limits"]["active_roadmaps"] = 1
    await handle(event("core.entitlement.changed", **change))
    assert await _statuses() == {ids[0]: "active", ids[1]: "paused"}


async def _statuses() -> dict[str, str]:
    async with session_scope() as session:
        return {str(goal.id): goal.status for goal in (await session.scalars(select(Goal))).all()}


async def test_badges_and_sessions_count_only_when_connected(client: httpx.AsyncClient) -> None:
    badge = {"badge_id": "b1", "user_id": "sara", "achievement_id": "a", "level": 3, "verify_url": "https://t.example/b1"}
    await handle(event("tavan.badge.issued", **badge))
    assert await rows("sara") == {}
    for kind in ("tavan", "tajrobe"):
        await client.put(f"/api/v1/me/connections/{kind}", json={"enabled": True}, headers=auth())
    await handle(event("tavan.badge.issued", **badge))
    done = {"session_id": "s1", "mentor_id": "m", "user_id": "sara", "starts_at": "2026-01-01", "status": "completed"}
    await handle(event("tajrobe.session.completed", **done))
    assert await _evidence() == {"tavan_badge", "tajrobe_session"}
    await handle(event("tavan.badge.revoked", badge_id="b1", user_id="sara"))
    assert await _evidence() == {"tajrobe_session"}
    await client.put("/api/v1/me/connections/tajrobe", json={"enabled": False}, headers=auth())
    assert await _evidence() == set()


async def _evidence() -> set[str]:
    async with session_scope() as session:
        return set((await session.scalars(select(SkillEvidence.source))).all())


async def test_messages_that_are_not_ours(db: None, core: FakeCore) -> None:
    assert not await process(b"not json")
    assert not await handle(event("core.user.updated", user_id="sara"))
    async with session_scope() as session:
        assert await session.scalar(select(func.count()).select_from(ProcessedEvent)) == 0


async def test_a_deletion_that_names_nobody_stays_open_with_an_alarm(db: None, core: FakeCore) -> None:
    assert not await process(json.dumps(event("core.user.deleted")).encode())  # no user_id
    async with session_scope() as session:
        [kept] = (await session.scalars(select(ProcessedEvent))).all()
    assert (kept.type, kept.open_event is not None, "user_id" in (kept.last_error or "")) == ("core.user.deleted", True, True)


def test_consumed_events_match_the_manifest() -> None:
    assert sorted(HANDLERS) == sorted(manifest()["events"]["consumes"])
    assert len(TOPICS) == len(set(TOPICS))
