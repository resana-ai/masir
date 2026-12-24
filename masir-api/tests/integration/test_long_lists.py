"""A long list comes in parts: each answer says which rows it holds, and the rest can be reached."""

import json
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest

from masir_api.database import session_scope
from masir_api.mcp.actions import ACTIONS, inputs
from masir_api.models import (
    BusyPeriod,
    Exercise,
    Goal,
    LearningResource,
    LibraryItem,
    ReadinessSnapshot,
    ResourceSkillTag,
    ReviewCard,
    Roadmap,
    Role,
    RoleSkillRequirement,
    Skill,
    SkillEvidence,
    UserResourceAction,
    UserSkill,
)
from masir_api.services.card_service import today
from tests.integration.test_mcp_server import ok, rpc
from tests.support import Catalogue, agent, auth

ME = "sara"


@pytest.fixture
async def many(catalogue: Catalogue) -> dict[str, UUID]:
    """45 of everything a person can have many of, and 60 skills whose name begins alike."""
    now = datetime.now(UTC)
    async with session_scope() as session:
        provider = (await session.get_one(LearningResource, catalogue.resources["SQL"])).provider_id
        skills = [Skill(id=uuid4(), name_fa=f"مهارت {n:02}", name_en=f"Skill {n:02}", category="data") for n in range(60)]
        session.add_all(skills)
        item = LibraryItem(id=uuid4(), user_id=ME, title="Fluent Python", format="book")
        goal = Goal(id=uuid4(), user_id=ME, role_id=catalogue.role)
        session.add_all([item, goal])
        await session.flush()
        for n, skill in enumerate(skills[:45]):
            course = LearningResource(
                id=uuid4(),
                provider_id=provider,
                title=f"Course {n:02}",
                url=f"https://school.example/many/{n}",
                skill_tags=[ResourceSkillTag(skill_id=catalogue.skills["Python"], relevance_score=1.0)],
            )
            session.add(course)
            await session.flush()
            session.add_all(
                [
                    UserSkill(user_id=ME, skill_id=skill.id, level=1, source="self_declared"),
                    SkillEvidence(user_id=ME, source="milestone", ref_id=f"r{n}", skill_id=skill.id, level=1),
                    UserResourceAction(user_id=ME, resource_id=course.id, is_saved=True),
                    ReviewCard(user_id=ME, item_id=item.id, question=f"q{n}", answer="a", made_by="person", due_on=today()),
                    ReadinessSnapshot(
                        user_id=ME, goal_id=goal.id, readiness_percentage=n, recorded_at=now - timedelta(days=n)
                    ),
                    BusyPeriod(
                        user_id=ME,
                        goal_id=goal.id,
                        start_date=date(2027, 1, 1) + timedelta(weeks=n),
                        end_date=date(2027, 1, 7) + timedelta(weeks=n),
                        capacity_percentage=50,
                        reason="personal",
                    ),
                    Roadmap(
                        user_id=ME, goal_id=goal.id, version=n + 1, title=f"m{n}", status="abandoned",
                        estimated_weeks_min=4, estimated_weeks_max=8, generated_by="masir-planner",
                    ),
                    Exercise(
                        source="quera", external_id=f"e{n}", title=f"e{n}", url=f"https://quera.org/{n}", topics=["go"],
                        read_at=now,
                    ),
                ]
            )  # fmt: skip
            if n < 44:
                session.add(LibraryItem(user_id=ME, title=f"b{n}", format="book"))
                session.add(Goal(user_id=ME, role_id=catalogue.role, status="abandoned"))
            if n < 43:
                session.add(Role(slug=f"role-{n}", title_fa=f"نقش {n}", title_en=f"Role {n}", level="junior", category="data"))
        wide = Role(
            id=uuid4(),
            slug="wide",
            title_fa="نقش بزرگ",
            title_en="Wide",
            level="senior",
            category="other",
            skill_requirements=[
                RoleSkillRequirement(
                    skill_id=s.id, skill_name_fa=s.name_fa, skill_name_en=s.name_en, importance="essential", min_level=2
                )
                for s in skills[:45]
            ],
        )
        session.add(wide)
        await session.flush()
        broad = Goal(id=uuid4(), user_id="omid", role_id=wide.id)
        session.add(broad)
        await session.commit()
        return {"goal_id": goal.id, "item_id": item.id, "broad": broad.id}


LISTS = {
    "list_goals": ("goals", 45),
    "list_my_skills": ("user_skills", 45),
    "list_my_library": ("list", 45),
    "list_item_cards": ("list", 45),
    "list_due_cards": ("due", 45),
    "list_saved_courses": ("list", 45),
    "list_skill_evidence": ("list", 45),
    "list_busy_weeks": ("list", 45),
    "list_roadmaps": ("list", 45),
    "get_readiness_history": ("list", 45),
    "list_roles": ("roles", 46),
}
NEEDS = {"list_item_cards": "item_id", "list_busy_weeks": "goal_id", "get_readiness_history": "goal_id"}


@pytest.mark.parametrize("tool", LISTS)
async def test_a_long_list_says_what_it_shows_and_leads_to_the_rest(
    client: httpx.AsyncClient, many: dict[str, UUID], tool: str
) -> None:
    name, total = LISTS[tool]
    given = {NEEDS[tool]: str(many[NEEDS[tool]])} if tool in NEEDS else {}
    who = agent(ME)
    if tool == "list_skill_evidence":
        # Personal evidence stays on the evidence page. Only the owner may page through it.
        blocked = await ok(client, tool, who, part=1)
        assert blocked["status"] == "needs_person" and "result" not in blocked
        assert blocked["link"].endswith("/evidence")
        who = auth(ME)
    seen: set[str] = set()
    for part, held in ((1, 20), (2, 20), (3, total - 40)):
        said = await ok(client, tool, who, part=part, **given)
        rows = said["result"] if name == "list" else said["result"][name]
        first = 20 * (part - 1)
        assert said["shown"][name] == f"{first + 1}-{first + held} of {total}", tool
        assert (len(rows), "more" in said) == (held, part < 3)
        seen |= {json.dumps(row, sort_keys=True) for row in rows}
    assert len(seen) == total
    beyond = await ok(client, tool, who, part=9, **given)
    assert beyond["shown"][name] == f"0 of {total}" and "more" not in beyond


@pytest.mark.parametrize(
    ("tool", "given", "key", "total"),
    [
        ("find_courses", {"query": "پایتون"}, "courses", 46),
        ("find_exercises", {"topic": "go"}, "exercises", 45),
        ("get_skill_gaps", {}, "gaps", 45),
    ],
)
async def test_a_search_says_how_many_there_are_and_leads_to_the_rest(
    client: httpx.AsyncClient, many: dict[str, UUID], tool: str, given: dict[str, Any], key: str, total: int
) -> None:
    who = agent("omid") if tool == "get_skill_gaps" else agent(ME)
    seen: set[str] = set()
    for part, held in ((1, 20), (2, 20), (3, total - 40)):
        said = await ok(client, tool, who, limit=20, part=part, **given)
        first = 20 * (part - 1)
        assert (said["total"], said["shown"]) == (total, f"{first + 1}-{first + held} of {total}")
        assert (len(said[key]), "more" in said) == (held, part < 3)
        seen |= {json.dumps(row, sort_keys=True) for row in said[key]}
    assert len(seen) == total


async def test_a_search_of_skills_that_finds_more_than_it_lists_says_so(
    client: httpx.AsyncClient, many: dict[str, UUID]
) -> None:
    said = await ok(client, "search_skills", agent(ME), q="Skill", part=3)
    assert (said["result"]["total"], said["shown"]["results"]) == (60, "41-50 of 50")
    assert said["note"].startswith("Only the closest 50 of 60")
    few = await ok(client, "search_skills", agent(ME), q="Skill 5")
    # Both words must match. Prefixes rank first, followed by 05, 15, 25, 35 and 45.
    names = [skill["name_en"] for skill in few["result"]["results"]]
    assert names == [f"Skill {n}" for n in range(50, 60)] + [f"Skill {n}5" for n in range(5)]
    assert few["result"]["total"] == len(names) and "note" not in few


async def test_evidence_search_keeps_personal_filters_and_links_private(
    client: httpx.AsyncClient, many: dict[str, UUID]
) -> None:
    tool = "list_skill_evidence"
    rows = (await ok(client, tool, auth(ME), part=3))["result"]
    assert len(rows) == 5
    selected = rows[-1]
    filters = {"skill_id": selected["skill_id"], "source": "milestone"}
    match = await ok(client, tool, auth(ME), **filters)
    assert match["result"] == [selected] and match["shown"]["list"] == "1-1 of 1"
    assert "more" not in match and match["link"].endswith("/evidence")
    assert not (await ok(client, tool, auth(ME), q="no-such-evidence-2919"))["result"]
    other = await ok(client, tool, auth("not-the-owner"), **filters)
    assert not other["result"]
    handoff = await ok(client, tool, agent(ME), q="private-phrase", **filters)
    assert handoff["status"] == "needs_person" and "result" not in handoff
    assert handoff["link"].endswith("/evidence") and "private-phrase" not in handoff["link"]


async def test_no_tool_that_reads_has_a_limit_of_its_own_without_a_way_to_the_rest(client: httpx.AsyncClient) -> None:
    published = {t["name"]: t["inputSchema"]["properties"] for t in (await rpc(client, "tools/list")).json()["result"]["tools"]}
    for action in ACTIONS:
        if action.kind == "read":
            assert not {"limit", "offset"} & {field.name for field in inputs(action)}, action.name
    assert all("part" in fields for fields in published.values() if "limit" in fields)
