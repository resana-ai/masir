"""Core ends a tool call after 30 seconds: Masir answers before that, and does and counts the work once."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import select, update

from masir_api.core import MasirCore
from masir_api.database import session_scope
from masir_api.mcp import waiting
from masir_api.models import ToolCall
from masir_api.services import roadmap_service
from masir_api.workers.jobs import clean_up
from tests.integration.test_agent_actions import decide
from tests.integration.test_mcp_server import error, ok
from tests.support import Catalogue, FakeCore, agent, auth, new_goal

NOTES = "A join puts the rows of two tables together."
CARD = {"question": "What does a join do?", "answer": "It joins rows", "quote": NOTES}


class SlowModel:
    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.asked = 0
        self.ready = asyncio.Event()
        self.answer: Any = {"cards": [CARD]}
        monkeypatch.setattr(MasirCore, "chat", self.chat)
        monkeypatch.setattr(waiting, "WAIT_SECONDS", 0.3)
        monkeypatch.setattr(waiting, "LOOK_AGAIN", 0.05)

    async def chat(self, *args: Any, **kwargs: Any) -> str:
        self.asked += 1
        await self.ready.wait()
        if isinstance(self.answer, Exception):
            raise self.answer
        return json.dumps(self.answer)


@pytest.fixture
def model(monkeypatch: pytest.MonkeyPatch) -> SlowModel:
    return SlowModel(monkeypatch)


@pytest.fixture
async def item(client: httpx.AsyncClient) -> str:
    made = await client.post("/api/v1/me/library", json={"title": "Learning SQL", "notes": NOTES}, headers=auth())
    return str(made.json()["id"])


async def calls() -> list[ToolCall]:
    async with session_scope() as session:
        return list((await session.scalars(select(ToolCall))).all())


async def told_long_ago() -> None:
    async with session_scope() as session:
        await session.execute(update(ToolCall).values(told_at=datetime.now(UTC) - timedelta(minutes=2)))
        await session.commit()


async def test_the_same_words_find_the_same_work(client: httpx.AsyncClient, item: str, model: SlowModel) -> None:
    for _ in range(3):
        waits = await ok(client, "draft_cards", agent(), item_id=item)
        assert (waits["status"], "exactly the same input" in waits["message"]) == ("working", True)
    assert model.asked == 1
    model.ready.set()
    for _ in range(2):  # told twice, in case the first answer was lost on its way
        assert (await ok(client, "draft_cards", agent(), item_id=item))["result"] == [CARD]
    assert model.asked == 1
    await told_long_ago()  # now the person wants others
    assert (await ok(client, "draft_cards", agent(), item_id=item))["status"] == "ok"
    assert model.asked == 2


async def test_two_calls_at_once_ask_the_model_once(
    client: httpx.AsyncClient, item: str, model: SlowModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(waiting, "WAIT_SECONDS", 20.0)  # as in production: a busy machine is no reason to say "working"
    model.ready.set()
    both = await asyncio.gather(*(ok(client, "draft_cards", agent(), item_id=item) for _ in range(2)))
    assert [one["result"] for one in both] == [[CARD], [CARD]]
    assert model.asked == 1


async def test_a_failure_is_told_once_and_can_be_tried_again(
    client: httpx.AsyncClient, item: str, model: SlowModel
) -> None:
    model.answer = KeyError("choices")
    assert (await ok(client, "draft_cards", agent(), item_id=item))["status"] == "working"
    model.ready.set()
    told = await ok(client, "draft_cards", agent(), item_id=item)
    assert (told["status"], told["result"]["notes"]) == ("without_ai", NOTES)  # what there is without a model
    assert await calls() == []
    model.answer = {"cards": [CARD]}
    assert (await ok(client, "draft_cards", agent(), item_id=item))["result"] == [CARD]


async def test_somebody_else_gets_nothing_of_it(client: httpx.AsyncClient, item: str, model: SlowModel) -> None:
    model.ready.set()
    await ok(client, "draft_cards", agent(), item_id=item)
    assert "not-found" in await error(client, "draft_cards", agent("omid"), item_id=item)


async def test_deleting_the_account_ends_it(client: httpx.AsyncClient, item: str, model: SlowModel) -> None:
    await ok(client, "draft_cards", agent(), item_id=item)
    assert (await client.delete("/api/v1/me", headers=auth())).status_code < 300
    model.ready.set()
    await asyncio.gather(*waiting._running)
    assert await calls() == []


async def test_old_calls_are_removed(client: httpx.AsyncClient, item: str, model: SlowModel) -> None:
    model.ready.set()
    await ok(client, "draft_cards", agent(), item_id=item)
    await clean_up()
    assert len(await calls()) == 1
    async with session_scope() as session:
        await session.execute(update(ToolCall).values(started_at=datetime.now(UTC) - timedelta(days=2)))
        await session.commit()
    await clean_up()
    assert await calls() == []


async def test_one_key_makes_one_record(
    client: httpx.AsyncClient, core: FakeCore, monkeypatch: pytest.MonkeyPatch
) -> None:
    decide(core, monkeypatch, "allow")
    titles = lambda: client.get("/api/v1/me/library", headers=auth())  # noqa: E731
    key = agent() | {"Idempotency-Key": "run-1:call-1"}
    both = await asyncio.gather(*(ok(client, "add_library_item", key, title="Algorithms") for _ in range(2)))
    again = await ok(client, "add_library_item", key, title="Algorithms")
    assert both[0] == both[1] == again
    assert (await titles()).text.count('"title":"Algorithms"') == 1
    # another key, another person or no key is another request
    for headers in (agent() | {"Idempotency-Key": "run-1:call-2"}, agent()):
        assert (await ok(client, "add_library_item", headers, title="Algorithms"))["result"]["id"] != again["result"]["id"]
    await ok(client, "add_library_item", agent("omid") | {"Idempotency-Key": "run-1:call-1"}, title="Algorithms")
    assert (await titles()).text.count('"title":"Algorithms"') == 3


async def test_a_repeated_key_gets_the_result_and_not_working_again(
    client: httpx.AsyncClient, item: str, model: SlowModel
) -> None:
    key = agent() | {"Idempotency-Key": "run-3:call-1"}
    assert (await ok(client, "draft_cards", key, item_id=item))["status"] == "working"
    model.ready.set()
    assert (await ok(client, "draft_cards", key, item_id=item))["result"] == [CARD]
    assert model.asked == 1


async def test_what_changed_nothing_may_be_tried_again_with_its_key(client: httpx.AsyncClient) -> None:
    key = agent() | {"Idempotency-Key": "run-2:call-1"}
    assert "not-found" in await error(client, "draft_cards", key, item_id="00000000-0000-4000-8000-000000000000")
    assert await calls() == []


async def test_a_roadmap_is_started_and_not_waited_for(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    goal = await new_goal(client, catalogue)
    begin, real = asyncio.Event(), roadmap_service.run_job

    async def slowly(*args: Any) -> bool:
        await begin.wait()
        return await real(*args)

    monkeypatch.setattr(roadmap_service, "run_job", slowly)
    normal = core._answer
    policy = {"/policies/check": {"decision": "allow"}}
    monkeypatch.setattr(core, "_answer", lambda request, path, body: policy.get(path) or normal(request, path, body))
    first = await asyncio.wait_for(ok(client, "make_roadmap", agent(), goal_id=goal, mode="simple"), 10)
    again = await asyncio.wait_for(ok(client, "make_roadmap", agent(), goal_id=goal, mode="simple"), 10)
    job = first["result"]["job_id"]
    assert again["result"]["job_id"] == job  # the same work, not a second roadmap
    begin.set()
    await asyncio.gather(*waiting._running)
    assert (await ok(client, "get_roadmap_job", agent(), job_id=job))["result"]["status"] == "completed"
