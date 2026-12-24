"""Role search, and market demand counted from Core's job postings."""

from uuid import uuid4

import httpx
import pytest

from masir_api.database import session_scope
from masir_api.services import market_service
from tests.support import Catalogue, FakeCore


def postings(count: int, skills: list[str]) -> list[dict[str, object]]:
    return [
        {"id": str(n), "title": "Data Analyst", "skills": skills, "city": "تهران", "remote_type": "remote" if n % 2 else "onsite"}
        for n in range(count)
    ]


async def measure(catalogue: Catalogue) -> None:
    async with session_scope() as session:
        await market_service.refresh(session, catalogue.role)
        await session.commit()


async def test_get_roles(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    data = (await client.get("/api/v1/roles")).json()
    assert {role["slug"] for role in data["roles"]} == {"data-analyst", "bi-developer"}
    assert data["pagination"] == {"total": 2, "limit": 20, "offset": 0, "has_next": False}
    for field in ("id", "slug", "title_fa", "title_en", "level", "category", "esco_id", "isco_code"):
        assert field in data["roles"][0]
    assert data["roles"][0]["level"] in ["intern", "junior", "mid", "senior"]


@pytest.mark.parametrize("query", ["داده", "data", "data analyst", "تحليلگر"])
async def test_search(client: httpx.AsyncClient, catalogue: Catalogue, query: str) -> None:
    """Persian, English, and Arabic letters typed on another keyboard."""
    data = (await client.get("/api/v1/roles", params={"q": query})).json()
    assert "data-analyst" in {role["slug"] for role in data["roles"]}


async def test_filters_and_pages(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    assert (await client.get("/api/v1/roles?level=senior")).json()["roles"] == []
    assert len((await client.get("/api/v1/roles?category=data")).json()["roles"]) == 2
    page = (await client.get("/api/v1/roles?limit=1")).json()
    assert (len(page["roles"]), page["pagination"]["has_next"]) == (1, True)
    assert (await client.get("/api/v1/roles?limit=200")).status_code == 422


async def test_market_demand_with_enough_postings(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue
) -> None:
    core.jobs = postings(120, ["sql", "Excel"])  # three pages; Excel is not in the taxonomy
    await measure(catalogue)
    data = (await client.get(f"/api/v1/roles/{catalogue.role}/market")).json()
    assert (data["sample_size"], data["insufficient_data"]) == (120, False)
    demands = {d["skill_name_en"].lower(): d for d in data["skill_demands"]}
    assert demands["sql"]["demand_percentage"] == 100.0
    assert demands["sql"]["skill_id"] == str(catalogue.skills["SQL"])
    assert demands["sql"]["essential"] is True
    assert demands["excel"]["skill_id"] is None
    assert all(d["sample_size"] == 120 for d in data["skill_demands"])
    assert {"start_date", "end_date"} <= data["observation_window"].keys()
    summary = data["market_summary"]
    assert (summary["total_postings"], summary["remote_percentage"], summary["cities"]) == (120, 50.0, ["تهران"])


async def test_market_demand_under_thirty_postings(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue
) -> None:
    core.jobs = postings(29, ["sql"])
    await measure(catalogue)
    data = (await client.get(f"/api/v1/roles/{catalogue.role}/market")).json()
    assert (data["sample_size"], data["insufficient_data"], data["skill_demands"]) == (29, True, [])
    assert data["market_summary"]["insufficient_data"] is True


async def test_market_demand_before_any_measurement(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    data = (await client.get(f"/api/v1/roles/{catalogue.role}/market")).json()
    assert (data["sample_size"], data["insufficient_data"], data["skill_demands"]) == (0, True, [])


async def test_market_demand_of_an_unknown_role(client: httpx.AsyncClient) -> None:
    response = await client.get(f"/api/v1/roles/{uuid4()}/market")
    assert response.status_code == 404
    assert "detail" in response.json()


async def test_a_failed_reading_keeps_the_last_figures(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue
) -> None:
    core.jobs = postings(40, ["sql"])
    await measure(catalogue)
    core.status["/search/jobs"] = 500
    with pytest.raises(Exception, match="refused"):
        await measure(catalogue)
    assert (await client.get(f"/api/v1/roles/{catalogue.role}/market")).json()["sample_size"] == 40


async def test_skill_autocomplete_and_assessment(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    found = (await client.get("/api/v1/skills", params={"q": "پایتون"})).json()["results"]
    assert [skill["id"] for skill in found] == [str(catalogue.skills["Python"])]
    info = (await client.get(f"/api/v1/skills/{catalogue.skills['Python']}/assessment")).json()
    assert [s["level"] for s in info["statements"]] == [0, 1, 2, 3, 4]
    assert (await client.get(f"/api/v1/skills/{uuid4()}/assessment")).status_code == 404
