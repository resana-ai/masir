"""Roadmaps: the job, the draft, activation, editing and completion."""

import asyncio
from uuid import uuid4

import httpx
import pytest

from masir_api.database import session_scope
from masir_api.models import Skill
from masir_api.services.roadmap_service import run_job
from tests.support import Catalogue, FakeCore, auth, new_goal, new_roadmap, published, rate


async def test_create_roadmap_async_job_response(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    payload = {
        "goal_id": await new_goal(client, catalogue),
        "mode": "full",
        "options": {"include_practice_projects": True, "max_weeks": 52, "difficulty_preference": "balanced"},
    }
    response = await client.post("/api/v1/roadmaps", json=payload, headers=auth())
    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data
    assert data["status"] == "queued"
    assert data["message"]


@pytest.mark.parametrize("weeks", [105, 120])
async def test_create_roadmap_validation_max_weeks_ceiling(client: httpx.AsyncClient, weeks: int) -> None:
    payload = {"goal_id": str(uuid4()), "mode": "full", "options": {"max_weeks": weeks}}
    assert (await client.post("/api/v1/roadmaps", json=payload, headers=auth())).status_code == 422


async def test_unknown_roadmap_and_job(client: httpx.AsyncClient) -> None:
    assert (await client.get(f"/api/v1/roadmaps/{uuid4()}", headers=auth())).status_code == 404
    assert (await client.get(f"/api/v1/jobs/{uuid4()}", headers=auth())).status_code == 404


async def test_cancel_an_active_draft_before_a_late_answer(
    client: httpx.AsyncClient, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    started, release = asyncio.Event(), asyncio.Event()

    async def defer(job_id: object) -> bool:
        return False

    async def wording(self: object, **kwargs: object) -> dict[str, str]:
        started.set()
        await release.wait()
        return {"title": "SQL practice", "description": "Join two tables"}

    goal = await new_goal(client, catalogue)
    with monkeypatch.context() as patch:
        patch.setattr("masir_api.routes.roadmaps.service.run_job", defer)
        queued = await client.post("/api/v1/roadmaps", headers=auth(), json={"goal_id": goal, "mode": "full"})
    path = f"/api/v1/jobs/{queued.json()['job_id']}"
    monkeypatch.setattr("masir_api.services.roadmap_service.CoreWriter.synthesize_milestone", wording)
    async with asyncio.timeout(10), asyncio.TaskGroup() as group:
        group.create_task(run_job())
        await started.wait()
        try:
            assert (await client.get(path, headers=auth())).json()["status"] == "in_progress"
            assert (await client.post(path + "/cancel", headers=auth("omid"))).status_code == 404
            for _ in range(2):
                stopped = await client.post(path + "/cancel", headers=auth())
                assert stopped.json()["status"] == "cancelled"
        finally:
            release.set()
    job = (await client.get(path, headers=auth())).json()
    assert job["status"] == "cancelled" and job["result_id"] is None
    assert (await client.get("/api/v1/roadmaps", headers=auth())).json() == []
    assert not await published("masir.roadmap.created")
    assert not await run_job()


async def test_generated_roadmap(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    """Ranges, never one figure; resources only from the catalogue; prerequisites first."""
    roadmap = await new_roadmap(client, await new_goal(client, catalogue), activate=False)
    assert roadmap["status"] == "draft"
    assert roadmap["estimated_weeks_min"] < roadmap["estimated_weeks_max"]
    order = [skill for m in roadmap["milestones"] for skill in m["skill_ids"]]
    assert order.index(str(catalogue.skills["SQL"])) < order.index(str(catalogue.skills["Python"]))
    used = {r["resource_id"] for m in roadmap["milestones"] for r in m["learning_resources"]}
    assert used
    assert used <= {str(r) for r in catalogue.resources.values()}
    [event] = await published("masir.roadmap.created")
    assert event["data"]["roadmap_id"] == roadmap["id"]


async def test_ai_wording_is_used_and_its_failure_is_not_hidden(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue
) -> None:
    goal = await new_goal(client, catalogue)

    async def make() -> dict[str, object]:
        job = (await client.post("/api/v1/roadmaps", json={"goal_id": goal, "mode": "full"}, headers=auth())).json()
        done = (await client.get(f"/api/v1/jobs/{job['job_id']}", headers=auth())).json()
        return (await client.get(f"/api/v1/roadmaps/{done['result_id']}", headers=auth())).json()

    core.chat = '{"title": "گام اول", "description": "شرح کوتاه"}'
    written = await make()
    assert written["generation_mode"] == "full"
    assert {m["title"] for m in written["milestones"]} == {"گام اول"}
    core.status["/ai"] = 503
    plain = await make()
    assert plain["generation_mode"] == "simple"
    assert plain["milestones"]


async def test_an_answer_that_is_not_json_is_asked_once_more(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue
) -> None:
    core.chat = "Here is your milestone: learn Python."
    goal = await new_goal(client, catalogue)
    job = (await client.post("/api/v1/roadmaps", json={"goal_id": goal, "mode": "full"}, headers=auth())).json()
    done = (await client.get(f"/api/v1/jobs/{job['job_id']}", headers=auth())).json()
    plan = (await client.get(f"/api/v1/roadmaps/{done['result_id']}", headers=auth())).json()
    assert plan["generation_mode"] == "simple"
    asked = core.sent("/ai/chat/completions")
    assert len(asked) == 2  # and not again for the next milestones
    wanted = asked[0]["response_format"]
    assert wanted["type"] == "json_schema"
    assert wanted["json_schema"]["schema"]["required"] == ["title", "description"]


async def test_an_answer_core_refuses_is_asked_once_more(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue
) -> None:
    core.chat = '{"title": "گام اول", "description": "شرح کوتاه"}'
    core.not_json = 1
    goal = await new_goal(client, catalogue)
    job = (await client.post("/api/v1/roadmaps", json={"goal_id": goal, "mode": "full"}, headers=auth())).json()
    done = (await client.get(f"/api/v1/jobs/{job['job_id']}", headers=auth())).json()
    plan = (await client.get(f"/api/v1/roadmaps/{done['result_id']}", headers=auth())).json()
    assert plan["generation_mode"] == "full"
    assert len(core.sent("/ai/chat/completions")) == len(plan["milestones"]) + 1


async def test_a_promise_from_the_model_is_dropped(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue
) -> None:
    core.chat = '{"title": "Job guaranteed", "description": "استخدام تضمینی"}'
    goal = await new_goal(client, catalogue)
    job = (await client.post("/api/v1/roadmaps", json={"goal_id": goal, "mode": "full"}, headers=auth())).json()
    done = (await client.get(f"/api/v1/jobs/{job['job_id']}", headers=auth())).json()
    text = (await client.get(f"/api/v1/roadmaps/{done['result_id']}", headers=auth())).text
    assert "guarantee" not in text
    assert "تضمین" not in text


async def test_incomplete_ai_response_uses_planner_for_every_milestone(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A draft labelled simple must never contain an unlabelled earlier AI answer."""
    goal = await new_goal(client, catalogue)
    answer = core._answer

    def once(request: httpx.Request, path: str, body: object) -> object:
        if path == "/ai/chat/completions":
            if len(core.sent(path)) == 1:
                core.chat = '{"title": "نمونهٔ تولیدشده", "description": "ردیف‌های مشابه را پیدا کنید و دلیل تکرار را توضیح دهید."}'
            else:
                core.chat = "unavailable"
        return answer(request, path, body)

    monkeypatch.setattr(core, "_answer", once)
    created = await client.post("/api/v1/roadmaps", json={"goal_id": goal, "mode": "full"}, headers=auth())
    assert created.status_code == 202
    result = (await client.get(f"/api/v1/jobs/{created.json()['job_id']}", headers=auth())).json()
    assert result["status"] == "completed"
    assert len(core.sent("/ai/chat/completions")) == 3
    assert result["ai_answered"] is False
    draft = (await client.get(f"/api/v1/roadmaps/{result['result_id']}", headers=auth())).json()
    assert draft["generation_mode"] == "simple"
    assert len(draft["milestones"]) > 1
    assert all(row["title"] != "نمونهٔ تولیدشده" for row in draft["milestones"])


async def test_wording_deadline_finishes_the_draft_and_cancels_the_request(
    client: httpx.AsyncClient, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    started = 0
    cancelled = False

    async def slow(self: object, **kwargs: object) -> None:
        nonlocal started, cancelled
        started += 1
        try:
            await asyncio.Event().wait()
        finally:
            cancelled = True

    monkeypatch.setattr("masir_api.services.roadmap_service.WORDING_SECONDS", 0.05)
    monkeypatch.setattr("masir_api.services.roadmap_service.CoreWriter.synthesize_milestone", slow)
    goal = await new_goal(client, catalogue)
    async with asyncio.timeout(5):
        created = await client.post("/api/v1/roadmaps", json={"goal_id": goal, "mode": "full"}, headers=auth())
    assert created.status_code == 202
    assert started == 1 and cancelled
    job = (await client.get(f"/api/v1/jobs/{created.json()['job_id']}", headers=auth())).json()
    assert job["status"] == "completed" and job["ai_answered"] is False
    draft = (await client.get(f"/api/v1/roadmaps/{job['result_id']}", headers=auth())).json()
    assert draft["generation_mode"] == "simple" and len(draft["milestones"]) > 1
    assert not await run_job()


async def test_impossible_plan_says_so(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue, weekly_hours=2)
    body = {"goal_id": goal, "mode": "simple", "options": {"max_weeks": 4}}
    job = (await client.post("/api/v1/roadmaps", json=body, headers=auth())).json()
    done = (await client.get(f"/api/v1/jobs/{job['job_id']}", headers=auth())).json()
    assert (done["status"], done["error_code"], done["result_id"]) == ("failed", "plan-infeasible", None)


async def test_activation_replaces_the_followed_roadmap(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    first = await new_roadmap(client, goal)
    second = await new_roadmap(client, goal)
    listed = (await client.get("/api/v1/roadmaps", params={"goal_id": goal}, headers=auth())).json()
    assert {r["id"]: r["status"] for r in listed} == {first["id"]: "abandoned", second["id"]: "active"}


async def test_monthly_review_limit(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    for _ in range(3):  # the first one is not a review
        await new_roadmap(client, goal, activate=False)
    refused = await client.post("/api/v1/roadmaps", json={"goal_id": goal}, headers=auth())
    assert (refused.status_code, refused.json()["limit"]) == (403, 2)


async def test_nothing_left_to_learn(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    await rate(client, dict.fromkeys(catalogue.skills.values(), 4))
    assert (await client.post("/api/v1/roadmaps", json={"goal_id": goal}, headers=auth())).status_code == 409


async def test_milestone_prerequisite_validation(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    """Python needs SQL first, so the two cannot change places."""
    roadmap = await new_roadmap(client, await new_goal(client, catalogue))
    by_skill = {skill: m for m in roadmap["milestones"] for skill in m["skill_ids"]}
    sql, python = (by_skill[str(catalogue.skills[name])] for name in ("SQL", "Python"))
    assert sql["id"] != python["id"]
    url = f"/api/v1/roadmaps/{roadmap['id']}/milestones/swap"
    body = {"from_sequence_order": sql["sequence_order"], "to_sequence_order": python["sequence_order"]}
    assert (await client.post(url, json=body, headers=auth())).status_code == 409
    order = [m["id"] for m in (await client.get(url.rsplit("/", 2)[0], headers=auth())).json()["milestones"]]
    assert order == [m["id"] for m in roadmap["milestones"]]


async def test_independent_milestones_can_change_places(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    # Remove only the prerequisite in this synthetic catalogue, before generating a plan.
    async with session_scope() as session:
        skill = await session.get_one(Skill, catalogue.skills["Python"])
        skill.prerequisite_skill_ids = []
        await session.commit()
    roadmap = await new_roadmap(client, await new_goal(client, catalogue))
    first, second = roadmap["milestones"]
    path = f"/api/v1/roadmaps/{roadmap['id']}"
    order = {"from_sequence_order": first["sequence_order"], "to_sequence_order": second["sequence_order"]}
    moved = await client.post(path + "/milestones/swap", json=order, headers=auth())
    assert moved.status_code == 200
    saved = (await client.get(path, headers=auth())).json()["milestones"]
    assert [(step["id"], step["sequence_order"]) for step in saved] == [(second["id"], 0), (first["id"], 1)]


async def test_completing_a_milestone(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    roadmap = await new_roadmap(client, goal)
    first = roadmap["milestones"][0]
    url = f"/api/v1/roadmaps/{roadmap['id']}/milestones/{first['id']}/complete"
    link = {"project_url": "https://example.com/my-project"}
    for _ in range(2):  # pressing twice changes nothing
        response = await client.post(url, json=link, headers=auth())
        assert (response.status_code, response.json()["status"]) == (200, "completed")
    [event] = await published("masir.milestone.completed")
    assert event["data"]["milestone_id"] == first["id"]
    assert "example.com" not in str(event)  # the link stays with the person
    readiness = (await client.get(f"/api/v1/goals/{goal}/readiness", headers=auth())).json()
    assert readiness["readiness_percentage"] > 0
    bad = await client.post(url, json={"project_url": "javascript:alert(1)"}, headers=auth())
    assert bad.status_code == 422


async def test_the_worker_finishes_a_job_whose_process_stopped(
    client: httpx.AsyncClient, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def stopped(job_id: object) -> bool:
        return False

    goal = await new_goal(client, catalogue)
    with monkeypatch.context() as patch:
        patch.setattr("masir_api.routes.roadmaps.service.run_job", stopped)
        job = (await client.post("/api/v1/roadmaps", json={"goal_id": goal}, headers=auth())).json()["job_id"]
        again = (await client.post("/api/v1/roadmaps", json={"goal_id": goal}, headers=auth())).json()["job_id"]
    assert again == job
    assert (await client.get(f"/api/v1/jobs/{job}", headers=auth())).json()["status"] == "queued"
    assert await run_job()
    assert not await run_job()
    assert (await client.get(f"/api/v1/jobs/{job}", headers=auth())).json()["status"] == "completed"
