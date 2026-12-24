"""The outbox, its relay, and the worker's clean-up."""

import json
import logging
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select, update

from masir_api.database import session_scope
from masir_api.models import OutboxEvent
from masir_api.workers import consumer, jobs, relay
from tests.support import Catalogue, auth, manifest, new_goal, new_roadmap, published, rate


class Broker:
    def __init__(self, fail_at: int | None = None) -> None:
        self.sent: list[tuple[str, dict[str, object], bytes]] = []
        self.fail_at = fail_at

    async def send_and_wait(self, topic: str, *, value: bytes, key: bytes, headers: list[tuple[str, bytes]]) -> None:
        if len(self.sent) == self.fail_at:
            raise ConnectionError("broker is down")
        self.sent.append((topic, json.loads(value), key))


@pytest.fixture
async def used(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    roadmap = await new_roadmap(client, goal)
    url = f"/api/v1/roadmaps/{roadmap['id']}/milestones/{roadmap['milestones'][0]['id']}/complete"
    await client.post(url, json={}, headers=auth())
    await rate(client, dict.fromkeys(catalogue.skills.values(), 4))


async def test_exactly_the_declared_events_are_published(used: None) -> None:
    events = await published()
    assert {event["type"] for event in events} == set(manifest()["events"]["publishes"])
    for event in events:
        assert event["specversion"] == "1.0"
        assert event["data"]["user_id"] == "sara"
        assert not event["data"].keys() & {"name", "email", "phone", "project_url"}


async def test_relay_sends_in_order_and_once(used: None) -> None:
    broker = Broker(fail_at=1)
    assert await relay.relay_once(broker) == 1  # the second one failed and stays
    broker.fail_at = None
    assert await relay.relay_once(broker) == 2
    assert await relay.relay_once(broker) == 0
    async with session_scope() as session:
        order = [str(e) for e in (await session.scalars(select(OutboxEvent.id).order_by(OutboxEvent.created_at, OutboxEvent.id))).all()]
    assert [event["id"] for _, event, _ in broker.sent] == order


async def test_relay_and_consumer_stop_cleanly_without_kafka(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO):
        await relay.main()
        await consumer.main()
    assert caplog.text.count("KAFKA_BOOTSTRAP is not set") == 2


async def test_clean_up_keeps_what_was_not_sent(used: None) -> None:
    async with session_scope() as session:
        old = datetime.now(UTC) - timedelta(days=31)
        first = await session.scalar(select(OutboxEvent.id).limit(1))
        await session.execute(update(OutboxEvent).values(created_at=old))
        await session.execute(update(OutboxEvent).where(OutboxEvent.id == first).values(published_at=old))
        await session.commit()
    await jobs.clean_up()
    assert len(await published()) == 2
