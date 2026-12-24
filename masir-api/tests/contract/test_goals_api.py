"""Goals: limits of the request, the plan's limit from Core, and the gap analysis."""

from uuid import uuid4

import httpx
import pytest

from masir_api.database import session_scope
from masir_api.models import Role
from masir_api.services import market_service
from tests.support import Catalogue, FakeCore, auth, new_goal, new_roadmap, rate, week


@pytest.mark.parametrize(
    "field", [{"weekly_hours": 1}, {"weekly_hours": 45}, {"target_readiness": 0.3}, {"target_readiness": 1.0}]
)
async def test_create_goal_validation(client: httpx.AsyncClient, field: dict[str, float]) -> None:
    response = await client.post("/api/v1/goals", json={"role_id": str(uuid4()), **field}, headers=auth())
    assert response.status_code == 422


async def test_goal_for_an_unknown_role(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    response = await client.post("/api/v1/goals", json={"role_id": str(uuid4())}, headers=auth())
    assert response.status_code == 404


async def test_get_nonexistent_goal_gaps_returns_404(client: httpx.AsyncClient) -> None:
    assert (await client.get(f"/api/v1/goals/{uuid4()}/gaps", headers=auth())).status_code == 404


async def test_goal_life_cycle(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue, user_id="omid")
    listed = (await client.get("/api/v1/goals", headers=auth())).json()
    assert [g["id"] for g in listed["goals"]] == [goal]
    assert listed["goals"][0]["user_id"] == "sara"
    assert (listed["active_count"], listed["quota_limit"], listed["can_create_more"]) == (1, 1, False)

    paused = await client.patch(f"/api/v1/goals/{goal}", json={"status": "paused"}, headers=auth())
    assert paused.json()["status"] == "paused"
    for status, expected_active in (("active", 1), ("achieved", 0)):
        changed = await client.patch(
            f"/api/v1/goals/{goal}", json={"weekly_hours": 7, "status": status}, headers=auth()
        )
        assert changed.status_code == 200
        refreshed = (await client.get("/api/v1/goals", headers=auth())).json()
        [saved] = refreshed["goals"]
        assert (saved["id"], saved["status"], saved["weekly_hours"]) == (goal, status, 7)
        assert refreshed["active_count"] == expected_active
        assert refreshed["can_create_more"] == (expected_active == 0)
    assert (await client.delete(f"/api/v1/goals/{goal}", headers=auth())).status_code == 204
    assert (await client.get(f"/api/v1/goals/{goal}", headers=auth())).status_code == 404


async def test_free_plan_active_goal_limit(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    first = await new_goal(client, catalogue)
    second = {"role_id": str(catalogue.other_role)}
    refused = await client.post("/api/v1/goals", json=second, headers=auth())
    assert refused.status_code == 403
    assert refused.json()["limit"] == 1
    # a paused goal frees the place, and cannot come back while the place is taken
    await client.patch(f"/api/v1/goals/{first}", json={"status": "paused"}, headers=auth())
    assert (await client.post("/api/v1/goals", json=second, headers=auth())).status_code == 201
    resumed = await client.patch(f"/api/v1/goals/{first}", json={"status": "active"}, headers=auth())
    assert resumed.status_code == 403


async def test_an_organisation_plan_counts_only_for_its_members(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue
) -> None:
    core.entitlements["org-1"] = {
        "plan": "org",
        "plan_id": "masir-org",
        "plan_name": {"fa": "سازمانی", "en": "Organisation"},
        "limits": {"active_roadmaps": 2},
    }
    core.relations["org-1", "sara"] = "member"
    for role in (catalogue.role, catalogue.other_role):
        body = {"role_id": str(role)}
        assert (await client.post("/api/v1/goals", json=body, headers=auth(org="org-1"))).status_code == 201
    await new_goal(client, catalogue, "omid")
    body = {"role_id": str(catalogue.other_role)}
    assert (await client.post("/api/v1/goals", json=body, headers=auth("omid", org="org-1"))).status_code == 403


async def test_gaps_follow_levels_and_real_demand(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue
) -> None:
    goal = await new_goal(client, catalogue)
    await rate(client, {catalogue.skills["SQL"]: 1})
    before = (await client.get(f"/api/v1/goals/{goal}/gaps", headers=auth())).json()
    assert {g["skill_name_en"]: g["current_level"] for g in before["essential_gaps"]} == {"SQL": 1, "Python": 0}
    all_gaps = [*before["essential_gaps"], *before["bonus_gaps"]]
    for gap in all_gaps:
        assert gap["gap_size"] == gap["required_level"] - gap["current_level"]
        assert gap["estimated_hours"] == 20 * gap["gap_size"]
    assert before["summary"]["total_estimated_hours"] == sum(g["estimated_hours"] for g in all_gaps)
    assert all(g["market_demand"] is None for g in before["essential_gaps"])  # nothing was measured yet

    core.jobs = [{"id": str(n), "title": "تحلیلگر داده", "skills": ["sql"] if n < 30 else []} for n in range(40)]
    async with session_scope() as session:
        await market_service.refresh(session, catalogue.role)
        await session.commit()
        assert await session.get(Role, catalogue.role)
    after = (await client.get(f"/api/v1/goals/{goal}/gaps", headers=auth())).json()
    assert {g["skill_name_en"]: g["market_demand"] for g in after["essential_gaps"]} == {"SQL": 0.75, "Python": 0.0}


async def test_deleting_a_goal_removes_its_plan(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    roadmap = await new_roadmap(client, goal)
    await client.get(f"/api/v1/weekly-plans/{week()}", headers=auth())
    assert (await client.delete(f"/api/v1/goals/{goal}", headers=auth())).status_code == 204
    assert (await client.get(f"/api/v1/roadmaps/{roadmap['id']}", headers=auth())).status_code == 404
