"""Refused for good, or only away: what the relay, the audit entries and the consumer do, with the real client."""

import json
import logging
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select, update

from masir_api.database import session_scope
from masir_api.models import Goal, OutboxEvent, ProcessedEvent
from masir_api.services.outbox import announce, record
from masir_api.workers import jobs
from masir_api.workers.consumer import finish_open, process
from masir_api.workers.relay import relay_once, send_audits
from tests.integration.test_privacy import event
from tests.support import Catalogue, FakeCore, auth, new_goal


class MessageSizeTooLargeError(Exception):
    """Kafka's own answer has this name."""


class Broker:
    def __init__(self, away: bool = False, bad: dict[str, Exception] | None = None) -> None:
        self.sent: list[tuple[str, int]] = []
        self.asked = 0
        self.away, self.bad = away, bad or {}

    async def send_and_wait(self, topic: str, *, value: bytes, key: bytes, headers: list[tuple[str, bytes]]) -> None:
        self.asked += 1
        data = json.loads(value)["data"]
        if self.away:
            raise ConnectionError("broker is away")
        if problem := self.bad.get(f"{key.decode()}{data['n']}"):
            raise problem
        self.sent.append((key.decode(), data["n"]))


async def write(*names: str) -> None:
    """``a1`` is the first event about record ``a``."""
    for name in names:
        async with session_scope() as session:
            announce(session, "masir.roadmap.created", key=name[0], user_id=f"usr_{name[0]}", data={"n": int(name[1])})
            await session.commit()


async def waiting() -> list[OutboxEvent]:
    async with session_scope() as session:
        return list((await session.scalars(select(OutboxEvent).where(OutboxEvent.published_at.is_(None)))).all())


async def test_one_failed_record_cannot_occupy_every_batch(db: None) -> None:
    await write("a1", "a2", "a3", "b1")
    broker = Broker(bad={"a1": ConnectionError()})
    assert await relay_once(broker, batch=2) == 1
    assert broker.sent == [("b", 1)]
    broker.bad.clear()
    assert await relay_once(broker) == 3
    assert broker.sent == [("b", 1), ("a", 1), ("a", 2), ("a", 3)]


async def test_an_event_that_can_never_be_sent_is_set_aside_and_the_rest_goes_on(
    db: None, caplog: pytest.LogCaptureFixture
) -> None:
    await write("a1", "a2", "b1", "a3")
    broker = Broker(bad={"a1": MessageSizeTooLargeError()})
    assert await relay_once(broker) == 3
    assert broker.sent == [("a", 2), ("b", 1), ("a", 3)]
    [aside] = await waiting()
    assert aside.set_aside_at and aside.last_error == "MessageSizeTooLargeError"
    assert "set aside" in caplog.text
    assert await relay_once(broker) == 0 and broker.asked == 4  # not tried for ever


async def test_one_that_is_not_taken_holds_back_only_its_own_record(db: None) -> None:
    await write("a1", "a2", "b1", "c1", "b2")
    broker = Broker(bad={"a1": ConnectionError()})
    assert await relay_once(broker) == 3
    assert broker.sent == [("b", 1), ("c", 1), ("b", 2)]
    broker.bad.clear()
    assert await relay_once(broker) == 2
    assert broker.sent[3:] == [("a", 1), ("a", 2)]


async def test_a_broker_that_is_away_loses_nothing(db: None) -> None:
    names = ["a1", "b1", "c1", "d1", "e1", "f1"]
    await write(*names)
    broker = Broker(away=True)
    assert await relay_once(broker) == 0
    assert broker.asked == 3  # it does not wait for a dead broker once per event
    assert all(row.set_aside_at is None for row in await waiting())
    broker.away = False
    assert await relay_once(broker) == 6
    assert [f"{key}{n}" for key, n in broker.sent] == names


async def note(*actions: str) -> None:
    for action in actions:
        async with session_scope() as session:
            record(session, "usr_a", action, "x", org_id=None if action.startswith("data") else "org-1")
            await session.commit()


async def test_audit_entries_wait_while_core_is_away(core: FakeCore, db: None) -> None:
    await note("cohort.created", "cohort.closed")
    # the first is Masir's own sign-in, which says nothing about an entry
    for path, status in (("/oauth/token", 403), ("/audit", 503), ("/audit", 429), ("/audit", 401)):
        core.status = {path: status}
        assert await send_audits() == 0
        assert [row.set_aside_at for row in await waiting()] == [None, None]
    core.calls.clear()
    core.keys.clear()
    core.status.clear()
    assert await send_audits() == 2
    sent = [(key, body) for key, (_, path, body) in zip(core.keys, core.calls, strict=True) if path == "/audit"]
    assert [key for key, _ in sent] == [body["events"][0]["meta"]["entry_id"] for _, body in sent]
    assert [b["events"][0]["action"] for b in core.sent("/audit")] == ["masir.cohort.created", "masir.cohort.closed"]
    assert await waiting() == []


@pytest.mark.parametrize("status", [403, 404, 422])
async def test_a_refused_audit_entry_is_set_aside_but_never_that_of_an_erasure(
    core: FakeCore, db: None, status: int, caplog: pytest.LogCaptureFixture
) -> None:
    await note("cohort.created", "data.erased")
    core.status["/audit"] = status
    assert await send_audits() == 0
    left = {row.event["action"]: row for row in await waiting()}
    assert left["masir.cohort.created"].set_aside_at and str(status) in str(left["masir.cohort.created"].last_error)
    assert left["masir.data.erased"].set_aside_at is None
    assert "ALARM" in caplog.text
    core.status.clear()
    assert await send_audits() == 1
    assert core.sent("/audit")[-1]["events"][0]["action"] == "masir.data.erased"


async def test_the_entry_of_an_erasure_outlives_the_erasure(client: httpx.AsyncClient, core: FakeCore) -> None:
    core.status["/audit"] = 503
    assert (await client.delete("/api/v1/me", headers=auth())).status_code == 200
    assert (await client.delete("/api/v1/me", headers=auth())).status_code == 200
    core.status.clear()
    assert await send_audits() == 2


@pytest.mark.parametrize("status", [403, 404, 422])
async def test_a_refused_deletion_stays_open_and_others_go_on(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue, status: int, caplog: pytest.LogCaptureFixture
) -> None:
    for person in ("sara", "omid"):
        await new_goal(client, catalogue, person)
    core.status["/dsr/one"] = status
    first = event("core.dsr.requested", dsr_id="one", kind="delete", subject={"user_id": "sara"})
    assert not await process(json.dumps(first).encode())  # returns, so that the offset moves on
    second = event("core.dsr.requested", dsr_id="two", kind="delete", subject={"user_id": "omid"})
    assert await process(json.dumps(second).encode())
    assert await owners() == ["sara"]
    assert "ALARM" in caplog.text

    async with session_scope() as session:
        await session.execute(update(ProcessedEvent).values(processed_at=datetime.now(UTC) - timedelta(days=365)))
        await session.commit()
    await jobs.clean_up()
    caplog.clear()
    assert await finish_open() == 0
    assert "ALARM" in caplog.text  # in every round
    core.status.clear()
    with caplog.at_level(logging.INFO):
        assert await finish_open() == 1
    assert await owners() == []
    assert len(core.sent("/dsr/one/result")) == 3 and await finish_open() == 0


async def numbers(client: httpx.AsyncClient) -> dict[str, int]:
    answer = await client.get("/metrics")
    assert answer.status_code == 200 and answer.headers["content-type"].startswith("text/plain")
    lines = [line for line in answer.text.splitlines() if not line.startswith("#")]
    return {name.removeprefix("masir_"): int(value) for name, value in (line.rsplit(" ", 1) for line in lines)}


async def test_the_numbers_behind_the_alerts(client: httpx.AsyncClient, core: FakeCore) -> None:
    request, entry, oldest = 'refused{kind="data_request"}', 'refused{kind="entry"}', "outbox_oldest_waiting_seconds"
    assert await numbers(client) == {request: 0, entry: 0, oldest: 0}
    await write("a1")
    async with session_scope() as session:
        await session.execute(update(OutboxEvent).values(created_at=datetime.now(UTC) - timedelta(seconds=400)))
        await session.commit()
    assert 400 <= (await numbers(client))[oldest] < 430
    await relay_once(Broker(bad={"a1": MessageSizeTooLargeError()}))
    await process(json.dumps(event("tavan.badge.revoked")).encode())
    assert await numbers(client) == {request: 0, entry: 2, oldest: 0}
    core.status = {"/audit": 503, "/dsr": 404}
    await note("data.erased")
    await send_audits()
    assert (await numbers(client))[request] == 0  # Core is only away
    core.status["/audit"] = 403
    await send_audits()
    gone = event("core.dsr.requested", dsr_id="one", kind="delete", subject={"user_id": "sara"})
    await process(json.dumps(gone).encode())
    assert (await numbers(client))[request] == 2


async def owners() -> list[str]:
    async with session_scope() as session:
        return sorted((await session.scalars(select(Goal.user_id))).all())


async def test_a_malformed_event_is_passed_over_with_a_record_but_a_deletion_stays_open(
    core: FakeCore, db: None
) -> None:
    assert not await process(json.dumps(event("tavan.badge.revoked")).encode())
    assert not await process(json.dumps(event("core.dsr.requested", dsr_id="x", kind="forget", subject={"user_id": "a"})).encode())
    async with session_scope() as session:
        kept = {row.type: row for row in (await session.scalars(select(ProcessedEvent))).all()}
    assert kept["tavan.badge.revoked"].open_event is None and "badge_id" in str(kept["tavan.badge.revoked"].last_error)
    assert kept["core.dsr.requested"].open_event
