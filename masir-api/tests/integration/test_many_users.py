"""What many people at once need: shared limits, no connection held while the model thinks, and jobs that can stop."""

import asyncio

import httpx
import pytest
from sqlalchemy import event, update

from masir_api import database
from masir_api.database import session_scope
from masir_api.models import RoadmapJob
from masir_api.services import rate_limit
from masir_api.services.roadmap_service import claim, run_job
from tests.support import Catalogue, FakeCore, auth, new_goal


async def _queue(client: httpx.AsyncClient, goal: str, monkeypatch: pytest.MonkeyPatch, mode: str = "full") -> str:
    """A job that the request itself does not run."""

    async def nothing(job_id: object = None) -> bool:
        return False

    with monkeypatch.context() as patch:
        patch.setattr("masir_api.routes.roadmaps.service.run_job", nothing)
        answer = await client.post("/api/v1/roadmaps", json={"goal_id": goal, "mode": mode}, headers=auth())
    return str(answer.json()["job_id"])


async def test_changes_are_limited_for_each_person(client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rate_limit, "WRITES", 2)
    monkeypatch.setattr(rate_limit, "this_minute", lambda: 7)
    body = {"code": "NOPE-NOPE"}
    url = "/api/v1/me/study-groups/join"
    assert [(await client.post(url, json=body, headers=auth())).status_code for _ in range(3)] == [410, 410, 429]
    assert (await client.post(url, json=body, headers=auth("omid"))).status_code == 410
    assert (await client.get("/api/v1/me/study-groups", headers=auth())).status_code == 200  # reading goes on
    monkeypatch.setattr(rate_limit, "this_minute", lambda: 8)
    assert (await client.post(url, json=body, headers=auth())).status_code == 410


async def test_no_connection_is_held_while_the_model_thinks(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    job = await _queue(client, await new_goal(client, catalogue), monkeypatch)
    assert database._engine is not None
    engine = database._engine.sync_engine
    held: list[int] = [0]  # connections out of the pool now
    while_waiting: list[int] = []
    event.listen(engine, "checkout", lambda *_: held.__setitem__(0, held[0] + 1))
    event.listen(engine, "checkin", lambda *_: held.__setitem__(0, held[0] - 1))

    async def slow(self: object, messages: object, **_: object) -> str:
        while_waiting.append(held[0])
        return '{"title": "گام", "description": "شرح"}'

    monkeypatch.setattr("masir_api.core.MasirCore.chat", slow)
    assert await run_job()
    done = (await client.get(f"/api/v1/jobs/{job}", headers=auth())).json()
    assert (done["status"], done["ai_answered"]) == ("completed", True)
    assert while_waiting and set(while_waiting) == {0}


async def test_a_job_stops_when_the_person_says_so(
    client: httpx.AsyncClient, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    goal = await new_goal(client, catalogue)
    job = await _queue(client, goal, monkeypatch)
    assert (await client.post(f"/api/v1/jobs/{job}/cancel", headers=auth("omid"))).status_code == 404

    async def stopped_meanwhile(self: object, messages: object, **_: object) -> str:
        assert (await client.post(f"/api/v1/jobs/{job}/cancel", headers=auth())).status_code == 200
        return '{"title": "گام", "description": "شرح"}'

    monkeypatch.setattr("masir_api.core.MasirCore.chat", stopped_meanwhile)
    assert await run_job()
    done = (await client.get(f"/api/v1/jobs/{job}", headers=auth())).json()
    assert (done["status"], done["result_id"]) == ("cancelled", None)
    assert (await client.get("/api/v1/roadmaps", headers=auth())).json() == []
    assert not await run_job()  # nobody takes it up again


async def test_a_silent_model_is_reported_and_the_plan_is_kept(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    core.status["/ai"] = 503
    job = await _queue(client, await new_goal(client, catalogue), monkeypatch)
    assert await run_job()
    done = (await client.get(f"/api/v1/jobs/{job}", headers=auth())).json()
    assert (done["status"], done["ai_answered"], done["result_id"] is None) == ("completed", False, False)


async def test_two_workers_never_take_the_same_job(
    client: httpx.AsyncClient, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    job = await _queue(client, await new_goal(client, catalogue), monkeypatch, "simple")
    taken = await asyncio.gather(*(claim() for _ in range(5)))
    assert [str(one) for one in taken if one] == [job]
    async with session_scope() as session:
        await session.execute(update(RoadmapJob).values(status="queued"))
        await session.commit()
    await asyncio.gather(*(run_job() for _ in range(5)))
    assert len((await client.get("/api/v1/roadmaps", headers=auth())).json()) == 1
