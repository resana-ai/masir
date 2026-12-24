"""Evidence search must include older work, preserve its owner and keep one link across skills."""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import httpx
from sqlalchemy import select

from masir_api.database import session_scope
from masir_api.models import Milestone, PracticeProject, ProjectEvidence, SkillEvidence
from tests.support import Catalogue, agent, auth, new_goal, new_roadmap

BASE = "/api/v1/me/evidence"
OLD = "https://portfolio.example/older"
OTHER = "https://portfolio.example/private-other-attachment"


async def test_private_history_beyond_500_and_replace_one_project(
    client: httpx.AsyncClient, catalogue: Catalogue
) -> None:
    plan = await new_roadmap(client, await new_goal(client, catalogue))
    first = plan["milestones"][0]
    step = UUID(first["id"])
    sql, python = catalogue.skills["SQL"], catalogue.skills["Python"]
    async with session_scope() as session:
        milestone = await session.get_one(Milestone, step)
        milestone.title = "گزارش یکپارچهٔ کارکنان"
        milestone.skill_ids = [str(sql), str(python)]
        session.add(
            PracticeProject(
                milestone_id=step,
                title=milestone.title,
                brief="demo",
                detailed_requirements="write a report",
                estimated_hours=3,
            )
        )
        await session.commit()
    completed = await client.post(
        f"/api/v1/roadmaps/{plan['id']}/milestones/{step}/complete", json={"project_url": OLD}, headers=auth()
    )
    assert completed.status_code == 200, completed.text
    async with session_scope() as session:
        link = await session.scalar(select(ProjectEvidence).where(ProjectEvidence.user_id == "sara"))
        assert link is not None
        assert link.portfolio_url == OLD
        competing = SkillEvidence(
            id=uuid4(),
            user_id="omid",
            source="milestone",
            ref_id=str(step),
            skill_id=sql,
            details={"project_url": OTHER},
        )
        session.add(competing)
        stranger_id = competing.id
        for n in range(501):
            session.add(
                SkillEvidence(
                    user_id="sara",
                    source="tavan_badge",
                    skill_id=sql,
                    ref_id=f"badge-{n}",
                    created_at=datetime.now(UTC) + timedelta(seconds=n),
                    details={"verify_url": "https://issuer.test/badge"},
                )
            )
        await session.commit()
    page = await client.get(BASE + "/history", params={"limit": 10, "page": 51}, headers=auth())
    assert page.status_code == 200, page.text
    assert page.json()["total"] == 503
    assert len(page.json()["items"]) == 3
    assert OTHER not in page.text
    params = {"q": "يكپارچه كاركنان", "skill_id": str(sql)}
    found = await client.get(BASE + "/history", params=params, headers=auth())
    assert found.json()["total"] == 1
    item = found.json()["items"][0]
    assert item["url"] == OLD
    assert item["title"] == "گزارش یکپارچهٔ کارکنان"
    assert item["version"] == 1
    assert item["editable"]
    assert (await client.get(BASE + "/history", headers=agent())).status_code == 403
    assert (await client.get(BASE + "/history", params=params, headers=auth("omid"))).json()["total"] == 0
    target = BASE + "/" + item["id"] + "/link"
    changes = {"url": "https://portfolio.example/new", "version": 1}
    for who, path in [
        (auth("omid"), target),
        (auth(), f"{BASE}/{stranger_id}/link"),
        (auth(), f"{BASE}/{uuid4()}/link"),
    ]:
        denied = await client.put(path, json=changes, headers=who)
        assert denied.status_code == 404
        assert OLD not in denied.text
        assert OTHER not in denied.text
    assert (await client.put(target, json=changes, headers=agent())).status_code == 403
    for unsafe in ("javascript:alert(1)", "https://user:pass@portfolio.example/", "https://example.test/" + "x" * 500):
        assert (await client.put(target, json={**changes, "url": unsafe}, headers=auth())).status_code == 422
    badge_id = page.json()["items"][0]["id"]
    lock = await client.put(BASE + "/" + badge_id + "/link", json=changes, headers=auth())
    assert lock.status_code == 404
    attempts = await asyncio.gather(
        *(client.put(target, json={**changes, "url": f"{changes['url']}-{i}"}, headers=auth()) for i in range(2))
    )
    assert sorted(result.status_code for result in attempts) == [200, 409]
    changed = next(result.json() for result in attempts if result.status_code == 200)
    assert changed["version"] == 2
    assert changed["url"] in {changes["url"] + "-0", changes["url"] + "-1"}
    both = await client.get(BASE + "/history", params={"q": "کارکنان", "source": "milestone"}, headers=auth())
    assert both.json()["total"] == 2
    assert {e["url"] for e in both.json()["items"]} == {changed["url"]}
    assert {e["version"] for e in both.json()["items"]} == {2}
    assert OLD not in both.text
    async with session_scope() as session:
        project = await session.scalar(select(ProjectEvidence).where(ProjectEvidence.user_id == "sara"))
        assert project is not None
        assert project.portfolio_url == changed["url"]
        assert (await session.get_one(SkillEvidence, stranger_id)).details == {"project_url": OTHER}
        assert (await session.get_one(Milestone, step)).status == "completed"
