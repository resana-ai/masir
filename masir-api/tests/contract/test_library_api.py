"""The person's own books and courses, own tasks of a week, and honest prices."""

from datetime import UTC, datetime

import httpx

from masir_api.database import session_scope
from masir_api.models import LearningResource
from tests.support import Catalogue, auth, new_goal, new_roadmap, week

URL = "/api/v1/me/library"
BOOK = {"title": "پایتون روان", "author": "Luciano Ramalho", "url": "https://book.example/fluent"}


async def test_a_library_is_private(client: httpx.AsyncClient) -> None:
    made = await client.post(URL, json=BOOK, headers=auth())
    assert (made.status_code, made.json()["format"], made.json()["progress"]) == (201, "book", 0)
    one = f"{URL}/{made.json()['id']}"
    changed = await client.patch(one, json={"progress": 40, "notes": "فصل ۱"}, headers=auth())
    assert (changed.json()["progress"], changed.json()["notes"], changed.json()["author"]) == (40, "فصل ۱", BOOK["author"])
    assert (await client.get(URL, headers=auth("omid"))).json() == []
    for method in ("GET", "PATCH", "DELETE"):
        body = {"json": {"progress": 1}} if method == "PATCH" else {}
        assert (await client.request(method, one, headers=auth("omid"), **body)).status_code == 404
    assert (await client.delete(one, headers=auth())).status_code == 204
    assert (await client.get(URL, headers=auth())).json() == []


async def test_what_a_library_refuses(client: httpx.AsyncClient) -> None:
    for wrong in ({"title": "x"}, {**BOOK, "url": "javascript:alert(1)"}, {**BOOK, "progress": 101}, {**BOOK, "format": "tape"}):
        assert (await client.post(URL, json=wrong, headers=auth())).status_code == 422
    assert (await client.get(URL)).status_code == 401


async def test_own_tasks_sit_beside_the_roadmap(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    plan = f"/api/v1/weekly-plans/{week()}"
    item = (await client.post(URL, json=BOOK, headers=auth())).json()
    task = await client.post(f"{plan}/tasks", json={"library_item_id": item["id"], "estimated_hours": 2}, headers=auth())
    assert task.status_code == 201, task.text
    assert (task.json()["title"], task.json()["is_own"], task.json()["library_item_id"]) == (BOOK["title"], True, item["id"])
    await new_roadmap(client, goal)  # the roadmap still fills the week, within what is left of its hours
    data = (await client.get(plan, headers=auth())).json()
    assert {t["is_own"] for t in data["tasks"]} == {True, False}
    assert sum(t["estimated_hours"] for t in data["tasks"]) <= data["target_hours"]
    planned = next(t for t in data["tasks"] if not t["is_own"])
    assert (await client.delete(f"{plan}/tasks/{planned['id']}", headers=auth())).status_code == 404
    assert (await client.delete(f"{plan}/tasks/{task.json()['id']}", headers=auth("omid"))).status_code == 404
    assert (await client.delete(f"{plan}/tasks/{task.json()['id']}", headers=auth())).status_code == 204
    assert (await client.post(f"{plan}/tasks", json={}, headers=auth())).status_code == 422
    other = {"library_item_id": item["id"]}
    await new_goal(client, catalogue, "omid")
    assert (await client.post(f"{plan}/tasks", json=other, headers=auth("omid"))).status_code == 404


async def test_a_price_nobody_could_read_is_not_free(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    async with session_scope() as session:
        row = await session.get_one(LearningResource, catalogue.resources["SQL"])
        row.price_toman, row.last_checked = None, datetime(2026, 12, 23, tzinfo=UTC)
        await session.commit()
    data = (await client.get(f"/api/v1/resources/{catalogue.resources['SQL']}")).json()
    assert (data["is_free"], data["price_toman"], data["last_checked"][:10]) == (False, None, "2026-12-23")
    free = (await client.get("/api/v1/resources", params={"free_only": True})).json()
    assert str(catalogue.resources["SQL"]) not in [r["id"] for r in free["resources"]]
    assert free["total"] == 2
