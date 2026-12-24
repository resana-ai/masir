"""The resource catalogue: public reading, and what a signed-in person can do with a resource."""

from uuid import uuid4

import httpx

from masir_api.database import session_scope
from masir_api.models import LearningResource, ResourceSkillTag
from tests.support import Catalogue, auth


async def test_list_resources(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    data = (await client.get("/api/v1/resources", params={"language": "fa", "access_label": "direct"})).json()
    assert data["total"] == len(data["resources"]) == 3
    item = next(r for r in data["resources"] if r["id"] == str(catalogue.resources["Python"]))
    assert item["title"] == "Python course"
    assert (item["language"], item["access_label"]) == ("fa", "direct")
    assert (item["is_affiliate"], item["is_free"], item["quality_score"]) == (False, True, 4.0)
    only = await client.get("/api/v1/resources", params={"skill_id": str(catalogue.skills["SQL"])})
    assert [r["id"] for r in only.json()["resources"]] == [str(catalogue.resources["SQL"])]


async def test_resource_detail(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    data = (await client.get(f"/api/v1/resources/{catalogue.resources['Python']}")).json()
    assert data["provider_name"] == "Example School"
    assert data["accessible_alternatives"] == []


async def test_a_paid_foreign_resource_gets_direct_alternatives(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    async with session_scope() as session:
        original = await session.get_one(LearningResource, catalogue.resources["SQL"])
        paid = LearningResource(
            provider_id=original.provider_id,
            title="Paid SQL",
            url="https://paid.example",
            language="en",
            format="video",
            level="beginner",
            price_usd=20,
            access_label="fx_payment",
            is_affiliate=True,
        )
        session.add(paid)
        await session.flush()
        session.add(ResourceSkillTag(resource_id=paid.id, skill_id=catalogue.skills["SQL"]))
        await session.commit()
        paid_id = paid.id
    data = (await client.get(f"/api/v1/resources/{paid_id}")).json()
    assert [r["id"] for r in data["accessible_alternatives"]] == [str(catalogue.resources["SQL"])]
    same = (await client.get(f"/api/v1/resources/{paid_id}/alternatives")).json()
    assert same == data["accessible_alternatives"]


async def test_get_resource_not_found(client: httpx.AsyncClient) -> None:
    assert (await client.get(f"/api/v1/resources/{uuid4()}")).status_code == 404


async def test_three_people_mark_a_link_broken(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    resource = str(catalogue.resources["SQL"])
    url = f"/api/v1/resources/{resource}/report-broken"
    for person in ("sara", "sara", "omid"):  # the same person counts once
        data = (await client.post(url, json={"reason": "404"}, headers=auth(person))).json()
    assert (data["resource_id"], data["reported_broken"]) == (resource, True)
    assert (data["broken_reports_count"], data["status"]) == (2, "active")
    data = (await client.post(url, json={}, headers=auth("nima"))).json()
    assert data["status"] == "broken"
    assert (await client.get("/api/v1/resources")).json()["total"] == 2


async def test_save_resource(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    url = f"/api/v1/resources/{catalogue.resources['SQL']}/save"
    assert (await client.post(url, json={"is_saved": True}, headers=auth())).json()["is_saved"] is True
    saved = (await client.get("/api/v1/me/resources", headers=auth())).json()
    assert [r["id"] for r in saved] == [str(catalogue.resources["SQL"])]
    assert (await client.get("/api/v1/me/resources", headers=auth("omid"))).json() == []


async def test_rate_resource(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    url = f"/api/v1/resources/{catalogue.resources['SQL']}"
    assert (await client.post(f"{url}/rate", json={"rating": 5}, headers=auth())).json()["rating"] == 5
    await client.post(f"{url}/rate", json={"rating": 2}, headers=auth("omid"))
    data = (await client.get(url)).json()
    assert (data["community_rating"], data["ratings_count"], data["quality_score"]) == (3.5, 2, 4.0)
    assert (await client.post(f"{url}/rate", json={"rating": 6}, headers=auth())).status_code == 422
