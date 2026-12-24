"""Masir with the other products: what it asks them, what their events bring, and the published contracts."""

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from masir_api.events import make_event
from masir_api.events.handlers import HANDLERS, handle
from masir_api.services import neighbours
from tests.support import Catalogue, FakeCore, auth, manifest, new_goal, new_roadmap, published, rate

CONTRACTS = Path(__file__).parents[3] / "contracts" / "events"


def event(type_: str, id_: str, **data: object) -> dict[str, object]:
    return make_event("masir.a.b", subject="x", data=data, source="https://core.test") | {"type": type_, "id": id_}


def product(name: str) -> dict[str, Any]:
    return {
        "id": name,
        "public_url": f"https://{name}.test",
        "mcp": {"url": f"https://api-{name}.test/mcp/", "audience": name},
    }


@pytest.fixture(autouse=True)
def nothing_kept() -> None:
    neighbours._kept.clear()


@pytest.fixture
def siblings(core: FakeCore) -> FakeCore:
    core.products = [product(name) for name in ("jaryan", "tavan", "tajrobe", "sohbat")]
    jobs = [
        {"id": str(n), "skills": ["sql", "Excel"] if n else ["Python"], "published_at": f"2026-12-2{n}T08:00:00Z"} for n in range(3)
    ]
    core.public["api-jaryan.test/v1/jobs"] = {"jobs": jobs, "total": 3}
    core.public["api-tavan.test/v1/tests"] = lambda q: {"items": [{"id": "t"}] if q["q"] == "SQL" else [], "next_cursor": None}
    core.public["api-tajrobe.test/v1/mentors"] = lambda q: {"items": [{}, {}] if q["skill"] == "Python" else [], "total": 2}
    return core


async def test_a_goal_shows_what_the_other_products_really_have(
    client: httpx.AsyncClient, siblings: FakeCore, catalogue: Catalogue
) -> None:
    goal = await new_goal(client, catalogue)
    body = (await client.get(f"/api/v1/goals/{goal}/opportunities", headers=auth())).json()
    openings = body["openings"]
    assert (openings["count"], openings["more"], openings["newest_at"]) == (3, False, "2026-12-22T08:00:00Z")
    assert openings["url"].startswith("https://jaryan.test/jobs?q=")
    assert {s["skill_name_en"]: s["count"] for s in openings["skills"]} == {"SQL": 2, "Python": 1}
    helped = {s["skill_name_en"]: (s["tests"], s["mentors"]) for s in body["skills"]}
    assert helped == {
        "SQL": ({"count": 1, "more": False, "url": "https://tavan.test/tests?q=SQL"}, None),
        "Python": (None, {"count": 2, "more": False, "url": "https://tajrobe.test/mentors?skill=Python"}),
    }
    assert body["practice"] == {"url": "https://sohbat.test/practice", "completed": 0, "last_at": None}
    asked = json.dumps([call for call in siblings.calls if ".test/v1/" in call[1]])
    assert "sara" not in asked


async def test_two_paths_side_by_side(client: httpx.AsyncClient, siblings: FakeCore, catalogue: Catalogue) -> None:
    await rate(client, {catalogue.skills["Python"]: 2})
    goal = await new_goal(client, catalogue)
    ask = {"role_id": [str(catalogue.role), str(catalogue.other_role)], "weekly_hours": 5}
    body = (await client.get("/api/v1/goals/compare", params=ask, headers=auth())).json()
    first, second = body["paths"]
    assert (first["goal_id"], second["goal_id"]) == (goal, None)
    gaps = (await client.get(f"/api/v1/goals/{goal}/gaps", headers=auth())).json()  # the same figures as the goal page
    assert first["readiness_percentage"] == gaps["summary"]["readiness_percentage"]
    assert first["hours"] == gaps["summary"]["total_estimated_hours"]
    assert first["weeks"] == -(-first["hours"] // 5)
    both = {gap["skill_id"] for gap in first["gaps"]} & {gap["skill_id"] for gap in second["gaps"]}
    for path in (first, second):
        assert {gap["skill_id"] for gap in path["gaps"] if gap["shared"]} == both
    assert first["openings"]["count"] == 3
    siblings.public.clear()
    neighbours._kept.clear()
    silent = (await client.get("/api/v1/goals/compare", params=ask, headers=auth())).json()
    assert [path["openings"] for path in silent["paths"]] == [None, None]


async def test_a_comparison_needs_two_known_roles_and_a_person(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    known, unknown = str(catalogue.role), "00000000-0000-4000-8000-000000000000"
    url = "/api/v1/goals/compare"
    assert (await client.get(url, params={"role_id": [known]}, headers=auth())).status_code == 422
    assert (await client.get(url, params={"role_id": [known, unknown]}, headers=auth())).status_code == 404
    assert (await client.get(url, params={"role_id": [known, str(catalogue.other_role)]})).status_code == 401


async def test_a_silent_or_unknown_product_is_left_out(
    client: httpx.AsyncClient, siblings: FakeCore, catalogue: Catalogue
) -> None:
    goal = await new_goal(client, catalogue)
    siblings.public.clear()
    siblings.products.pop()
    body = (await client.get(f"/api/v1/goals/{goal}/opportunities", headers=auth())).json()
    assert (body["openings"], body["skills"], body["practice"], body["matched_openings"]) == (None, [], None, 0)
    siblings.status["/products/sohbat"] = 503
    neighbours._kept.clear()
    assert (await client.get(f"/api/v1/goals/{goal}/opportunities", headers=auth())).status_code == 200
    assert (await client.get(f"/api/v1/goals/{goal}/opportunities", headers=auth("omid"))).status_code == 404


async def test_practice_and_matches_count_only_when_connected(
    client: httpx.AsyncClient, siblings: FakeCore, catalogue: Catalogue
) -> None:
    goal = await new_goal(client, catalogue)
    practice = {"user_id": "sara", "session_id": "ses-1", "language": "fa", "mode": "text", "duration_sec": 600, "competency_ids": []}
    await handle(event("sohbat.practice.completed", "before", **practice))
    for kind in ("sohbat", "jaryan"):
        await client.put(f"/api/v1/me/connections/{kind}", json={"enabled": True}, headers=auth())
    assert await handle(event("sohbat.practice.completed", "one", **practice)) is True
    assert await handle(event("sohbat.practice.completed", "one", **practice)) is False
    for id_, job in (("a", "job-1"), ("b", "job-1"), ("c", "job-2")):  # two alerts found the same opening
        await handle(event("jaryan.alert.matched", id_, user_id="sara", job_id=job, alert_id=id_, mode="instant"))
    body = (await client.get(f"/api/v1/goals/{goal}/opportunities", headers=auth())).json()
    assert (body["practice"]["completed"], body["matched_openings"]) == (1, 2)
    assert body["practice"]["last_at"]
    seen = (await client.get("/api/v1/me/evidence", headers=auth())).json()
    assert sorted(item["source"] for item in seen) == ["jaryan_match", "jaryan_match", "sohbat_practice"]
    assert all(item["received_at"] and item["level"] is None for item in seen)
    assert (await client.get("/api/v1/me/evidence", headers=auth("omid"))).json() == []
    await client.put("/api/v1/me/connections/jaryan", json={"enabled": False}, headers=auth())
    assert len((await client.get("/api/v1/me/evidence", headers=auth())).json()) == 1


async def test_a_visitor_sees_the_openings_of_a_role(client: httpx.AsyncClient, siblings: FakeCore, catalogue: Catalogue) -> None:
    role = (await client.get("/api/v1/roles")).json()["roles"][0]["id"]
    assert (await client.get(f"/api/v1/roles/{role}/openings")).json()["count"] == 3
    neighbours._kept.clear()
    siblings.public.clear()
    assert (await client.get(f"/api/v1/roles/{role}/openings")).json() is None


async def test_the_calendar_can_be_downloaded(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    answer = await client.get("/api/v1/me/calendar.ics", headers=auth())
    assert answer.status_code == 200
    assert answer.headers["content-type"].startswith("text/calendar")
    assert "BEGIN:VCALENDAR" in answer.text
    assert (await client.get("/api/v1/me/calendar.ics")).status_code == 401


async def test_events_match_their_contracts(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    roadmap = await new_roadmap(client, goal)
    await client.post(
        f"/api/v1/roadmaps/{roadmap['id']}/milestones/{roadmap['milestones'][0]['id']}/complete", json={}, headers=auth()
    )
    await rate(client, dict.fromkeys(catalogue.skills.values(), 4))
    seen = set()
    for one in await published():
        contract = json.loads((CONTRACTS / f"{one['type']}.json").read_text())
        assert set(one["data"]) == set(contract["properties"]["data"]["required"])
        seen.add(one["type"])
    assert seen == {path.stem for path in CONTRACTS.glob("*.json")} == set(manifest()["events"]["publishes"])


def test_every_consumed_event_is_declared() -> None:
    assert set(HANDLERS) == set(manifest()["events"]["consumes"])


async def test_a_finished_milestone_points_to_vitrin_only_when_it_is_installed(
    client: httpx.AsyncClient, core: FakeCore
) -> None:
    url = "/api/v1/goals/milestone-offer"
    assert (await client.get(url, headers=auth())).json() == {"url": None}
    core.products = [product("vitrin")]
    neighbours._kept.clear()
    assert (await client.get(url, headers=auth())).json()["url"].endswith("/facts")
