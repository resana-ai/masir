"""Coverage of a role's requirements, and the one announcement when the target is reached."""

from uuid import uuid4

import httpx

from masir_api.database import session_scope
from masir_api.services import market_service
from tests.support import Catalogue, FakeCore, auth, new_goal, published, rate


async def test_get_nonexistent_goal_readiness_returns_404(client: httpx.AsyncClient) -> None:
    assert (await client.get(f"/api/v1/goals/{uuid4()}/readiness", headers=auth())).status_code == 404


async def test_goal_readiness(client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    await rate(client, {catalogue.skills["SQL"]: 3})
    core.jobs = [{"id": str(n), "title": "Data Analyst", "skills": ["SQL"]} for n in range(120)]
    async with session_scope() as session:
        await market_service.refresh(session, catalogue.role)
        await session.commit()

    data = (await client.get(f"/api/v1/goals/{goal}/readiness", headers=auth())).json()
    assert data["goal_id"] == goal
    assert data["role_id"] == str(catalogue.role)
    assert data["role_slug"] == "data-analyst"
    assert data["readiness_percentage"] == 50.0  # one of two essential skills
    assert data["target_readiness"] == 0.7
    assert data["threshold_reached"] is False
    assert data["covered_skills_count"] == 1
    assert data["total_essential_skills"] == 2
    assert data["sample_size"] == 120
    assert data["is_data_sufficient"] is True

    assert "نیازهای این شغل را پوشش" in data["disclaimer_fa"]
    assert "تضمین نمی‌کند" in data["disclaimer_fa"]
    assert "احتمال استخدام" in data["disclaimer_fa"]
    assert "mathematical coverage" in data["disclaimer_en"].lower()
    assert "not represent employment probability" in data["disclaimer_en"].lower()

    assert [s["skill_name_en"] for s in data["covered_skills"]] == ["SQL"]
    assert "Python" in [s["skill_name_en"] for s in data["missing_skills"]]
    assert len(data["next_steps"]) > 0
    assert (await client.get("/api/v1/me/readiness", headers=auth())).json()["goal_id"] == goal


async def test_too_few_postings_are_called_insufficient(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    data = (await client.get(f"/api/v1/goals/{goal}/readiness", headers=auth())).json()
    assert (data["sample_size"], data["is_data_sufficient"]) == (0, False)


async def test_history_holds_only_real_measurements(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    url = f"/api/v1/goals/{goal}/readiness/history"
    for _ in range(3):  # reading adds nothing
        await client.get(f"/api/v1/goals/{goal}/readiness", headers=auth())
    await rate(client, {catalogue.skills["SQL"]: 3})
    trend = (await client.get(url, headers=auth())).json()
    assert [point["readiness_percentage"] for point in trend] == [0.0, 50.0]
    assert "recorded_at" in trend[0]


async def test_reaching_the_target_is_announced_once(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    ready = {catalogue.skills["SQL"]: 3, catalogue.skills["Python"]: 2}
    await rate(client, ready)
    await rate(client, {catalogue.skills["Python"]: 0})
    await rate(client, ready)
    await client.get(f"/api/v1/goals/{goal}/readiness", headers=auth())
    [event] = await published("masir.goal.readiness_reached")
    assert event["data"] == {
        "goal_id": goal,
        "role_id": str(catalogue.role),
        "level": "junior",
        "user_id": "sara",
    }
