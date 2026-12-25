"""Monthly caps per plan kind, and counting that cannot be raced."""

import asyncio

import httpx
import pytest

from masir_api.core_client import CoreError
from masir_api.database import session_scope
from masir_api.services.quota_service import TIER_DEFAULTS, Plan, consume, current_period, org_plan
from tests.support import Catalogue, FakeCore, auth, new_goal


def test_tier_defaults_match_specification() -> None:
    free = TIER_DEFAULTS["free"]
    assert free["active_goals"] == 1
    assert free["roadmap_reviews"] == 2
    assert free["role_suggestions"] == 5
    assert free["resource_saves"] == 50
    assert free["sms_reminders"] == 4
    assert free["project_options"] == 1
    assert free["can_view_detailed_market"] is False
    plus = TIER_DEFAULTS["plus"]
    assert plus["active_goals"] == 3
    assert plus["roadmap_reviews"] == 30
    assert plus["role_suggestions"] == 30
    assert plus["resource_saves"] == 500
    assert plus["sms_reminders"] == 12
    assert plus["project_options"] == 3
    assert plus["can_view_detailed_market"] is True


def test_period_key_format() -> None:
    year, month = current_period().split("-")
    assert (len(year), len(month)) == (4, 2)


def test_plan_limits_come_from_core() -> None:
    assert Plan("masir-free", {}, {}).active_goals == 1
    assert Plan("masir-plus", {}, {"active_roadmaps": 7}).active_goals == 7
    assert Plan("masir-plus", {}, {"active_roadmaps": None}).active_goals is None
    assert Plan("masir-gold", {}, {}).cap("resource_saves") == 50  # an unknown plan unlocks nothing


async def test_the_last_use_is_given_once(db: None) -> None:
    async def use() -> bool:
        async with session_scope() as session:
            allowed = await consume(session, "sara", "roadmap_reviews", 2)
            await session.commit()
            return allowed

    assert sorted(await asyncio.gather(*(use() for _ in range(6)))) == [False] * 4 + [True] * 2


async def test_parallel_goals_cannot_pass_the_limit(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    bodies = [{"role_id": str(role)} for role in (catalogue.role, catalogue.other_role)] * 3
    answers = await asyncio.gather(*(client.post("/api/v1/goals", json=b, headers=auth()) for b in bodies))
    assert sorted(a.status_code for a in answers).count(201) == 1


async def test_resource_save_limit(
    client: httpx.AsyncClient, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(TIER_DEFAULTS["free"], "resource_saves", 1)
    first, second = list(catalogue.resources.values())[:2]
    save = {"is_saved": True}
    assert (await client.post(f"/api/v1/resources/{first}/save", json=save, headers=auth())).status_code == 200
    refused = await client.post(f"/api/v1/resources/{second}/save", json=save, headers=auth())
    assert (refused.status_code, refused.json()["limit"]) == (403, 1)


async def test_my_plan_and_quota(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    await new_goal(client, catalogue)
    quota = (await client.get("/api/v1/me/quota", headers=auth())).json()
    assert quota["tier"] == "free"
    assert (quota["active_goals"]["used"], quota["active_goals"]["limit"], quota["active_goals"]["remaining"]) == (1, 1, 0)
    assert (await client.get("/api/v1/me/subscription", headers=auth())).status_code == 200


async def test_an_outage_is_not_read_as_no_plan(core: FakeCore) -> None:
    core.status["/entitlements"] = 500
    with pytest.raises(CoreError):
        await org_plan("org-1")
    core.status["/entitlements"] = 403
    assert await org_plan("org-1") is None
