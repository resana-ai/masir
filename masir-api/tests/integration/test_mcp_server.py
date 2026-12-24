"""The MCP endpoint over HTTP: the manifest's tools, their scopes, and honest answers."""

import asyncio
import json
from typing import Any

import httpx
import pytest

from masir_api.core import MasirCore
from masir_api.core_auth import Principal
from masir_api.core_client import CoreError
from masir_api.database import session_scope
from masir_api.mcp import tools as plan_tools
from masir_api.mcp_auth import outward_gate
from masir_api.models import Goal
from masir_api.services import market_service
from tests.support import (
    Catalogue,
    FakeCore,
    agent,
    auth,
    manifest,
    new_goal,
    new_roadmap,
    outside_app,
    rate,
    week_code,
)

DISALLOWED_PROMISES = [
    "guarantee",
    "promise",
    "probab",
    "will get hired",
    "certainty",
    "100% job",
    "تضمین",
    "احتمال قبولی",
    "استخدام قطعی",
]


async def rpc(client: httpx.AsyncClient, method: str, params: dict[str, Any] | None = None, **headers: str) -> httpx.Response:
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    accept = {"Accept": "application/json, text/event-stream"}
    return await client.post("/mcp/", json=body, headers=accept | headers)


async def call(client: httpx.AsyncClient, tool: str, headers: dict[str, str] | None = None, **arguments: Any) -> dict[str, Any]:
    response = await rpc(client, "tools/call", {"name": tool, "arguments": arguments}, **(auth() if headers is None else headers))
    assert response.status_code == 200, response.text
    return dict(response.json()["result"])


async def ok(client: httpx.AsyncClient, tool: str, headers: dict[str, str] | None = None, **arguments: Any) -> dict[str, Any]:
    result = await call(client, tool, headers, **arguments)
    text = result["content"][0]["text"]
    assert not result.get("isError"), text
    for term in DISALLOWED_PROMISES:
        assert term not in text.lower()
    return dict(json.loads(text))


async def error(client: httpx.AsyncClient, tool: str, headers: dict[str, str] | None = None, **arguments: Any) -> str:
    result = await call(client, tool, headers, **arguments)
    assert result["isError"] is True
    return str(result["content"][0]["text"])


async def test_mcp_initialize(client: httpx.AsyncClient) -> None:
    params = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}
    response = await rpc(client, "initialize", params)
    assert response.headers["content-type"].startswith("application/json")
    assert "mcp-session-id" not in response.headers  # stateless
    data = response.json()
    assert data["result"]["serverInfo"]["name"] == "masir"
    assert "tools" in data["result"]["capabilities"]


async def test_mcp_tools_list_is_the_manifest(client: httpx.AsyncClient) -> None:
    tools = (await rpc(client, "tools/list")).json()["result"]["tools"]
    assert {tool["name"] for tool in tools} == manifest()["tools"].keys()
    for tool in tools:
        names = tool["inputSchema"]["properties"].keys()
        assert not names & {"user_id", "ctx", "org_id", "confirmed", "human_reviewed"}, tool["name"]


async def test_mcp_auth_enforcement(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    for tool, arguments in {
        "create_career_plan": {"role": "data-analyst"},
        "get_skill_gaps": {},
        "search_records": {"q": "Analyst"},
        "get_next_steps": {},
        "log_progress": {"status": "busy_week"},
        "get_market_demand": {"role": "data-analyst"},
        "find_courses": {"query": "python"},
        "compare_courses": {"course_ids": [str(id_) for id_ in list(catalogue.resources.values())[:2]]},
        "find_exercises": {},
        "add_course_to_plan": {"course_id": str(catalogue.resources["SQL"])},
    }.items():
        assert "unauthenticated" in await error(client, tool, {}, **arguments)
        assert "unauthenticated" in await error(client, tool, {"Authorization": "Bearer bad-token"}, **arguments)
        assert "forbidden" in await error(client, tool, auth(scope="masir.settings:write"), **arguments)
        service = auth("masir-api", aud="masir", token_type="service")
        assert "forbidden" in await error(client, tool, service, **arguments)


async def test_unknown_host_is_refused(client: httpx.AsyncClient) -> None:
    assert (await rpc(client, "tools/list", Host="evil.example")).status_code == 421


async def test_create_career_plan_drafts_once(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    first = await ok(client, "create_career_plan", agent(), role="data-analyst", weekly_hours=8)
    assert first["status"] == "draft"
    assert first["est_weeks"]["min"] < first["est_weeks"]["max"]
    assert first["top_gaps"][0]["name"] == "اس‌کیوال"
    assert first["review_url"] == f"https://masir.test/roadmaps/{first['roadmap_id']}"
    again = await ok(client, "create_career_plan", agent(), role="Data Analyst", weekly_hours=8)
    assert (again["goal_id"], again["roadmap_id"]) == (first["goal_id"], first["roadmap_id"])
    assert (await client.get(f"/api/v1/goals/{first['goal_id']}", headers=auth("omid"))).status_code == 404


async def test_plan_retry_checks_the_current_permission(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    key = {"Idempotency-Key": "plan-review"}
    request = {"role": "data-analyst", "weekly_hours": 8}
    first = await ok(client, "create_career_plan", agent() | key, **request)
    assert first["status"] == "draft"
    reader = agent(scope="masir.goals:read")
    denial = await error(client, "create_career_plan", reader, **request)
    assert "forbidden" in denial and "masir.goals:write" in denial
    assert await error(client, "create_career_plan", reader | key, **request) == denial
    assert await ok(client, "create_career_plan", agent() | key, **request) == first
    [plan] = (await client.get("/api/v1/roadmaps", headers=auth())).json()
    assert plan["id"] == first["roadmap_id"] and plan["status"] == "draft"


@pytest.mark.parametrize("model", ["silent", "error", "prose"])
async def test_a_plan_is_kept_whatever_the_model_does(
    client: httpx.AsyncClient, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch, model: str
) -> None:
    go_on = asyncio.Event()

    async def chat(*args: Any, **kwargs: Any) -> str:
        if model == "silent":
            await go_on.wait()
        if model == "prose":
            return "Sure, here is a title."
        raise CoreError(503, "no model", "ai_unavailable")

    monkeypatch.setattr(MasirCore, "chat", chat)
    monkeypatch.setattr(plan_tools, "PLAN_WAIT_SECONDS", 1)
    said = await ok(client, "create_career_plan", agent(), role="data-analyst", weekly_hours=7)
    assert said["status"] == ("generating" if model == "silent" else "draft")
    [goal] = (await client.get("/api/v1/goals", headers=auth())).json()["goals"]
    assert (goal["id"], goal["weekly_hours"]) == (said["goal_id"], 7)  # while the model is still silent
    go_on.set()
    for _ in range(50):
        plans = (await client.get("/api/v1/roadmaps", headers=auth())).json()
        if plans:
            break
        await asyncio.sleep(0.1)
    again = await ok(client, "create_career_plan", agent(), role="data-analyst", weekly_hours=7)
    assert [plan["id"] for plan in plans] == [again["roadmap_id"]] and again["goal_id"] == said["goal_id"]


async def test_create_career_plan_refusals(client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue) -> None:
    assert "invalid-time-budget" in await error(client, "create_career_plan", role="data-analyst", weekly_hours=1)
    assert "invalid-time-budget" in await error(client, "create_career_plan", role="data-analyst", start_date="2020-01-01")
    assert "not-found" in await error(client, "create_career_plan", role="astronaut")
    core.status["/plans"] = 500
    assert "core-unavailable" in await error(client, "create_career_plan", role="data-analyst")


async def test_search_records_is_private_and_forgets_a_removed_goal(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    owner = agent(org_id="same")
    for headers in (owner, auth()):
        answer = await ok(client, "search_records", headers, q="ANALYST", limit=1)
        [row] = answer["items"]
        assert answer["total"] == 1 and row["id"] == goal and row["url"].endswith(f"/goals/{goal}")
        assert set(row) == {"id", "title", "kind", "note", "url"}
    empty = {"total": 0, "items": []}
    assert await ok(client, "search_records", agent("omid", org_id="same"), q="analyst") == empty
    assert await ok(client, "search_records", owner, q="?!") == empty
    assert "forbidden" in await error(client, "search_records", outside_app(), q="analyst")
    assert (await client.delete(f"/api/v1/goals/{goal}", headers=auth())).is_success
    assert await ok(client, "search_records", owner, q="analyst") == empty


async def test_search_records_pages_only_the_callers_matches(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    async with session_scope() as session:
        goals = [Goal(user_id="sara", role_id=catalogue.role) for _ in range(23)]
        session.add_all([*goals, Goal(user_id="omid", role_id=catalogue.role)])
        await session.flush()
        expected = {str(goal.id) for goal in goals}
        await session.commit()
    seen = set()
    for part, size in enumerate([10, 10, 3, 0], start=1):
        answer = await ok(client, "search_records", auth(), q="analyst", limit=10, part=part)
        assert len(answer["items"]) == size and answer["total"] == 23
        assert ("more" in answer) == (part < 3)
        seen.update(item["id"] for item in answer["items"])
    assert seen == expected


async def test_get_skill_gaps(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    assert "goal-not-found" in await error(client, "get_skill_gaps")
    goal = await new_goal(client, catalogue)
    await rate(client, {catalogue.skills["SQL"]: 2})
    data = await ok(client, "get_skill_gaps", limit=2)
    assert (data["goal_id"], data["insufficient_data"], len(data["gaps"])) == (goal, True, 2)
    sql = next(g for g in data["gaps"] if g["skill_id"] == str(catalogue.skills["SQL"]))
    assert (sql["current_level"], sql["required_level"], sql["demand_share"]) == (2, 3, None)
    assert "goal-not-found" in await error(client, "get_skill_gaps", auth("omid"), goal_id=goal)


async def test_get_next_steps(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    empty = await ok(client, "get_next_steps")
    assert (empty["tasks"], empty["next_milestone"]) == ([], None)
    assert "activates" in empty["note"]
    await new_roadmap(client, goal)
    data = await ok(client, "get_next_steps", week=week_code(1))
    assert data["week"] == week_code(1)
    assert data["next_milestone"]["est_weeks"]["min"] <= data["next_milestone"]["est_weeks"]["max"]
    links = {task["resource"]["url"] for task in data["tasks"] if task["resource"]}
    assert links
    assert all(link.startswith("https://school.example/") for link in links)
    assert "invalid-week" in await error(client, "get_next_steps", week="1405-W60")


async def test_log_progress(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    await new_roadmap(client, goal)
    task = (await ok(client, "get_next_steps", week=week_code(1)))["tasks"][0]["task_id"]
    data = await ok(client, "log_progress", agent(), status="done", task_id=task, minutes=60)
    assert (data["updated"], data["week"], data["week_progress"]["done_minutes"]) == (True, week_code(1), 60)
    assert "not-found" in await error(client, "log_progress", auth("omid"), status="done", task_id=task)
    assert "validation-error" in await error(client, "log_progress", status="done")
    busy = await ok(client, "log_progress", status="busy_week", week=week_code(3), capacity=25)
    assert busy["week"] == week_code(3)
    assert "guilt" not in json.dumps(busy)


async def test_get_market_demand(client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue) -> None:
    data = await ok(client, "get_market_demand", role="data-analyst")
    assert (data["sample_size"], data["skill_shares"], data["insufficient_data"]) == (0, [], True)
    core.jobs = [{"id": str(n), "title": "Data Analyst", "skills": ["SQL"] if n % 4 else []} for n in range(80)]
    async with session_scope() as session:
        await market_service.refresh(session, catalogue.role)
        await session.commit()
    data = await ok(client, "get_market_demand", role="data-analyst")
    assert (data["sample_size"], data["insufficient_data"]) == (80, False)
    [share] = data["skill_shares"]
    assert (share["skill_id"], share["share"], share["essential"]) == (str(catalogue.skills["SQL"]), 0.75, True)
    core.status["/search/jobs"] = 500
    assert "core-unavailable" in await error(client, "get_market_demand", role="data-analyst", region="شیراز")


async def test_protected_resource_metadata(client: httpx.AsyncClient) -> None:
    data = (await client.get("/.well-known/oauth-protected-resource/mcp")).json()
    assert data["authorization_servers"] == ["https://core.test"]
    declared = {scope["name"] for scope in manifest()["scopes"] if scope.get("agent") and scope.get("outside", True)}
    assert set(data["scopes_supported"]) == declared


# The gate every tool that changes something passes.


async def test_agent_that_needs_approval(core: FakeCore, monkeypatch: pytest.MonkeyPatch) -> None:
    answers = {"/policies/check": {"decision": "approval"}, "/approvals": {"approval_id": "approval-1"}}
    monkeypatch.setattr(core, "_answer", lambda request, path, body: answers.get(path, {"access_token": "t"}))
    who = Principal(sub="sara", kind="agent", agent="coach", org_id="org-1")
    result = await outward_gate(who, tool="share", summary="Share", payload={"a": 1})
    assert result == {"status": "pending_approval", "approval_id": "approval-1"}
    assert core.sent("/approvals")[0]["subject"] == "sara"
    core.status["/policies"] = 500
    with pytest.raises(Exception, match="unavailable"):
        await outward_gate(who, tool="share", summary="Share", payload={})
    assert await outward_gate(Principal(sub="sara"), tool="share", summary="Share", payload={}) is None


async def test_courses_come_from_the_catalogue_with_site_and_date(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    found = await ok(client, "find_courses", query="پایتون")
    assert [(c["title"], c["site"], c["price"]["free"]) for c in found["courses"]] == [("Python course", "Example School", True)]
    ids = [str(catalogue.resources[name]) for name in ("SQL", "Python")]
    compared = await ok(client, "compare_courses", course_ids=ids)
    assert [c["id"] for c in compared["courses"]] == ids
    assert compared["page"] == f"https://masir.test/resources/compare?ids={','.join(ids)}"
    assert await ok(client, "find_exercises", topic="python") == {"total": 0, "shown": "0 of 0", "exercises": []}


async def test_a_price_is_said_in_toman(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    for said in (500_000, "500,000", "۵۰۰۰۰۰", 25_000_000):
        found = await ok(client, "find_courses", query="پایتون", max_price_toman=said)
        assert "toman (" in found["max_price"]
    assert "۲۵ میلیون تومان" in found["max_price"]
    assert "max_price" not in await ok(client, "find_courses", query="پایتون", max_price_toman=0)
    for said in (25, "۵۰۰", 250_000_000):  # thousands or millions dropped, and rials sent as toman
        assert "500000 for 500 thousand toman" in await error(client, "find_courses", query="پایتون", max_price_toman=said)


async def test_an_agent_adds_a_course_only_after_approval(
    client: httpx.AsyncClient, catalogue: Catalogue, core: FakeCore
) -> None:
    course = {"course_id": str(catalogue.resources["Power BI"])}
    await new_goal(client, catalogue)
    assert "no-active-step" in await error(client, "add_course_to_plan", **course)
    goals = (await client.get("/api/v1/goals", headers=auth())).json()
    await new_roadmap(client, goals["goals"][0]["id"])
    assert "Power BI course" not in str(await _steps(client))
    core.status["/policies"] = core.status["/approvals"] = 403  # the scope is not granted yet
    assert "unavailable" in await error(client, "add_course_to_plan", agent(), **course)
    assert "Power BI course" not in str(await _steps(client))
    core.status.clear()
    added = await ok(client, "add_course_to_plan", **course)  # the person's own token
    assert added["status"] == "added"
    assert "Power BI course" in added["courses"]
    assert "Power BI course" in str(await _steps(client))


async def _steps(client: httpx.AsyncClient) -> list[Any]:
    return list((await client.get("/api/v1/roadmaps", headers=auth())).json())
