"""What a person decides about a goal, a week, the library and their searches is kept and does something."""

from datetime import date, timedelta

import httpx
import pytest

from masir_api.database import session_scope
from masir_api.models import LearningResource, ResourceSkillTag
from tests.integration.test_agent_actions import decide
from tests.integration.test_mcp_server import ok
from tests.support import Catalogue, FakeCore, agent, auth, new_goal, new_roadmap, week

LATER = (date.today() + timedelta(days=200)).isoformat()
LIKES = {"language": "en", "max_price": 100_000, "formats": ["text"]}


async def test_a_goal_keeps_its_reason_and_its_day(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue, reason="می‌خواهم شغلم را عوض کنم", ready_by=LATER)
    url = f"/api/v1/goals/{goal}"
    kept = (await client.get(url, headers=auth())).json()
    assert (kept["reason"], kept["ready_by"]) == ("می‌خواهم شغلم را عوض کنم", LATER)
    # what is not sent stays, null takes away
    changed = (await client.patch(url, json={"weekly_hours": 7}, headers=auth())).json()
    assert (changed["weekly_hours"], changed["reason"], changed["ready_by"]) == (7, kept["reason"], LATER)
    changed = (await client.patch(url, json={"ready_by": None}, headers=auth())).json()
    assert (changed["reason"], changed["ready_by"]) == (kept["reason"], None)
    past = await client.patch(url, json={"ready_by": "2020-01-01"}, headers=auth())
    assert (past.status_code, past.json()["field"]) == (422, "ready_by")
    assert "می‌خواهم" in (await client.get("/api/v1/me/export", headers=auth())).text
    assert (await client.get(url, headers=auth("omid"))).status_code == 404


async def test_courses_follow_how_the_person_learns(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    async with session_scope() as session:
        old = await session.get_one(LearningResource, catalogue.resources["SQL"])
        for title, language, kind, price in (
            ("Fits", "en", "text", 90_000),
            ("Both languages", "mixed", "text", 0),
            ("Too dear", "en", "text", 900_000),
            ("Price not known", "en", "text", None),
            ("A film", "en", "video", 0),
            ("Persian", "fa", "text", 0),
        ):
            row = LearningResource(
                provider_id=old.provider_id,
                title=title,
                url=f"https://school.example/{title}",
                language=language,
                format=kind,
                price_toman=price,
                access_label="direct",
            )
            row.skill_tags = [
                ResourceSkillTag(skill_id=skill, relevance_score=1.0) for skill in catalogue.skills.values()
            ]
            session.add(row)
        await session.commit()
    goal = await new_goal(client, catalogue, learning=LIKES)
    step = (await new_roadmap(client, goal))["milestones"][0]["id"]
    url = f"/api/v1/milestones/{step}/courses"

    async def titles(**asked: object) -> set[str]:
        return {one["course"]["title"] for one in (await client.get(url, params=asked, headers=auth())).json()}  # type: ignore[arg-type]

    assert await titles() == {"Fits", "Both languages"}
    everything = await titles(every=True)
    assert {"Fits", "Too dear", "Price not known"} <= everything
    changed = await client.patch(f"/api/v1/goals/{goal}", json={"learning": {}}, headers=auth())
    assert changed.json()["learning"] == {"language": None, "max_price": None, "formats": []}
    assert await titles() == everything
    assert (
        await client.patch(f"/api/v1/goals/{goal}", json={"learning": {"language": "xx"}}, headers=auth())
    ).status_code == 422


async def test_the_assistant_sets_the_same(
    client: httpx.AsyncClient, catalogue: Catalogue, core: FakeCore, monkeypatch: pytest.MonkeyPatch
) -> None:
    decide(core, monkeypatch, "allow")
    goal = await new_goal(client, catalogue)
    await ok(client, "update_goal", agent(), goal_id=goal, ready_by=LATER, learning=LIKES)
    kept = (await client.get(f"/api/v1/goals/{goal}", headers=auth())).json()
    assert (kept["ready_by"], kept["learning"]) == (LATER, LIKES)


async def test_a_week_is_arranged_and_an_open_task_moves_on(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    await new_goal(client, catalogue)
    this, following = (f"/api/v1/weekly-plans/{week(n)}" for n in (0, 1))
    body = {"title": "فصل سه", "day": 2, "important": True, "url": "https://example.org/a,b"}
    task = (await client.post(f"{this}/tasks", json=body, headers=auth())).json()
    assert (task["day"], task["important"], task["url"]) == (2, True, "https://example.org/a,b")
    one = f"{this}/tasks/{task['id']}"
    assert (await client.patch(one, json={"day": None}, headers=auth())).json()["important"] is True
    assert (await client.patch(one, json={"day": 7}, headers=auth())).status_code == 422
    for wrong in (
        client.patch(one, json={"day": 1}, headers=auth("omid")),
        client.post(f"{one}/next-week", headers=auth("omid")),
    ):
        assert (await wrong).status_code == 404
    feed = (await client.get("/api/v1/me/calendar.ics", headers=auth())).text
    assert "URL:https://example.org/a,b" in feed

    moved = await client.post(f"{one}/next-week", headers=auth())
    assert (moved.status_code, moved.json()["title"], moved.json()["url"]) == (201, "فصل سه", body["url"])
    assert [t["status"] for t in (await client.get(this, headers=auth())).json()["tasks"]] == ["skipped"]
    after = (await client.get(following, headers=auth())).json()["tasks"]
    assert [(t["title"], t["status"], t["important"], t["is_carried_over"]) for t in after] == [
        ("فصل سه", "pending", True, True)
    ]
    again = await client.post(f"{one}/next-week", headers=auth())
    assert (again.status_code, again.json()["type"].rsplit("/", 1)[1]) == (409, "task-closed")
    assert len((await client.get(following, headers=auth())).json()["tasks"]) == 1


async def test_the_library_is_searched_filtered_and_ordered(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    url = "/api/v1/me/library"
    for title, author, kind, progress in (
        ("برنامه‌نویسی روان", "رضا کاظمی", "book", 0),
        ("SQL from zero", None, "video", 40),
        ("Algorithms", None, "book", 100),
    ):
        body = {"title": title, "author": author, "format": kind, "progress": progress}
        assert (await client.post(url, json=body, headers=auth())).status_code == 201

    async def titles(**asked: str) -> list[str]:
        return [one["title"] for one in (await client.get(url, params=asked, headers=auth())).json()]

    assert (
        await titles(q="برنامه نويسي") == await titles(q="كاظمي") == await titles(state="new") == ["برنامه‌نویسی روان"]
    )
    assert await titles(state="reading") == await titles(format="video") == ["SQL from zero"]
    assert await titles(sort="progress") == ["Algorithms", "SQL from zero", "برنامه‌نویسی روان"]
    assert await titles(q="algo", state="finished", format="book") == ["Algorithms"]
    assert await titles(q="%") == []
    assert (await client.get(url, params={"state": "lost"}, headers=auth())).status_code == 422
    assert (await client.get(url, headers=auth("omid"))).json() == []


async def test_searches_keep_a_name(client: httpx.AsyncClient, db: None) -> None:
    url = "/api/v1/me/library/searches"
    first = await client.post(url, json={"name": "پایتون ارزان", "query": "q=python&cost=500000"}, headers=auth())
    assert first.status_code == 201, first.text
    again = await client.post(url, json={"name": "پایتون ارزان", "query": "q=python&cost=free"}, headers=auth())
    kept = (await client.get(url, headers=auth())).json()
    assert kept == [again.json()] and kept[0]["query"] == "q=python&cost=free"
    for wrong in ("//evil.example", "q=a#b", "q=<b>", ""):
        assert (await client.post(url, json={"name": "x", "query": wrong}, headers=auth())).status_code == 422, wrong
    assert (await client.get(url, headers=auth("omid"))).json() == []
    await client.delete(f"{url}/{kept[0]['id']}", headers=auth("omid"))
    assert len((await client.get(url, headers=auth())).json()) == 1
    for n in range(19):
        assert (await client.post(url, json={"name": f"n{n}", "query": "q=a"}, headers=auth())).status_code == 201
    assert (await client.post(url, json={"name": "one more", "query": "q=a"}, headers=auth())).status_code == 409
    assert (await client.delete(f"{url}/{kept[0]['id']}", headers=auth())).status_code == 204
    assert (await client.delete("/api/v1/me", headers=auth())).status_code == 200
    assert (await client.get(url, headers=auth())).json() == []


async def test_new_target_and_pace_keep_finished_work(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue, weekly_hours=10)
    plan = await new_roadmap(client, goal)
    base = f"/api/v1/roadmaps/{plan['id']}"
    completed = plan["milestones"][0]["id"]
    response = await client.post(f"{base}/milestones/{completed}/complete", json={}, headers=auth())
    assert response.status_code == 200
    before = (await client.get(base, headers=auth())).json()
    change = {"ready_by": LATER, "weekly_hours": 5}
    url = f"/api/v1/goals/{goal}"
    assert (await client.patch(url, json=change, headers=auth("omid"))).status_code == 404
    assert (await client.patch(url, json=change, headers=auth())).status_code == 200
    goal_after = (await client.get(url, headers=auth())).json()
    assert (goal_after["weekly_hours"], goal_after["ready_by"]) == (5, LATER)
    after = (await client.get(base, headers=auth())).json()
    assert after["status"] == "active"
    assert after["completion_percentage"] == before["completion_percentage"] > 0
    assert after["milestones"] == before["milestones"]
    assert next(m["status"] for m in after["milestones"] if m["id"] == completed) == "completed"
