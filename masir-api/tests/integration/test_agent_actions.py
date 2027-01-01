"""Everything a page can do has a tool or a reason, and a tool never does more than its route and class allow."""

import json
import re
from collections.abc import Awaitable, Callable
from datetime import date
from pathlib import Path
from typing import Any

import httpx
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from masir_api.core_auth import Principal, passed_the_gate
from masir_api.mcp import actions
from masir_api.mcp.actions import (
    ACTIONS,
    AGENT_SCOPES,
    COVERED,
    NO_TOOL,
    OPENED,
    OURS_ONLY,
    ROUTES,
    acts_for_assistants,
    inputs,
    person_only,
    scope_of,
    table,
    tools,
)
from tests.integration.test_mcp_server import call, error, ok, rpc
from tests.support import Catalogue, FakeCore, agent, auth, manifest, new_goal, new_roadmap, outside_app, week


def decide(core: FakeCore, monkeypatch: pytest.MonkeyPatch, decision: str, approval: str | None = None) -> None:
    normal = core._answer
    policy = {"decision": decision, **({"approval_id": approval} if approval else {})}
    answers = {"/policies/check": policy, "/approvals": {"approval_id": "approval-1"}}
    monkeypatch.setattr(core, "_answer", lambda request, path, body: answers.get(path) or normal(request, path, body))


def test_every_route_has_a_tool_or_a_reason() -> None:
    lists = [{action.route for action in ACTIONS}, set(COVERED), set(NO_TOOL)]
    assert set(ROUTES) == set().union(*lists)
    assert sum(map(len, lists)) == len(ROUTES) == len(ACTIONS) + len(COVERED) + len(NO_TOOL)
    assert set(COVERED.values()) <= tools().keys()


def test_the_manifest_and_the_table_say_the_same() -> None:
    assert manifest()["tools"] == tools()
    assert (Path(__file__).parents[3] / "docs/agent-actions.md").read_text() == table()


async def test_a_read_shows_the_person_their_own_things(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    found = await ok(client, "list_goals", agent())
    assert found["link"] == "https://masir.test/goals"
    assert goal in str(found["result"])
    assert goal not in str(await ok(client, "list_goals", agent("omid")))
    assert "goal-not-found" in await error(client, "get_goal", agent("omid"), goal_id=goal)


async def test_a_write_changes_only_what_was_said(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    goal = await new_goal(client, catalogue)
    before = (await client.get(f"/api/v1/goals/{goal}", headers=auth())).json()
    decide(core, monkeypatch, "allow")
    done = await ok(client, "update_goal", agent(), goal_id=goal, weekly_hours=6)
    assert (done["result"]["weekly_hours"], done["undo"]) == (6, "update_goal with the earlier values")
    assert done["result"]["target_readiness"] == before["target_readiness"]
    refused = await error(client, "update_goal", agent(), goal_id=goal, weekly_hours=90)
    assert "weekly_hours" in refused


async def test_a_small_edit_of_the_library_keeps_the_rest(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    added = await ok(client, "add_library_item", title="Fluent Python", notes="chapter 1", format="book")
    changed = await ok(client, "update_library_item", item_id=added["result"]["id"], progress=40)
    item = changed["result"]
    assert (item["title"], item["notes"], item["progress"]) == ("Fluent Python", "chapter 1", 40)


async def test_library_retry_observes_current_grants_and_caller(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    decide(core, monkeypatch, "allow")
    key = {"Idempotency-Key": "reading-list"}
    request = {"title": "Learning SQL", "format": "book"}
    added = await ok(client, "add_library_item", agent() | key, **request)
    item_id = added["result"]["id"]
    before = len(core.calls)
    limited = agent(scope="masir.goals:read")
    link = await ok(client, "add_library_item", limited, **request)
    assert link["status"] == "needs_person" and item_id not in str(link)
    assert await ok(client, "add_library_item", limited | key, **request) == link
    refused = await error(client, "add_library_item", outside_app() | key, **request)
    assert "forbidden" in refused and item_id not in refused
    assert await ok(client, "add_library_item", agent() | key, **request) == added
    assert len(core.calls) == before
    [item] = (await client.get("/api/v1/me/library", headers=auth())).json()
    assert item["id"] == item_id and item["title"] == "Learning SQL"


async def test_retrying_a_personal_activation_still_opens_the_review_page(
    client: httpx.AsyncClient, catalogue: Catalogue
) -> None:
    draft = await new_roadmap(client, await new_goal(client, catalogue), activate=False)
    key = {"Idempotency-Key": "start-roadmap"}
    activate = {"roadmap_id": draft["id"]}
    started = await ok(client, "activate_roadmap", auth() | key, **activate)
    assert started["result"]["status"] == "active"
    link = await ok(client, "activate_roadmap", agent(), **activate)
    assert link["status"] == "needs_person" and "result" not in link
    assert await ok(client, "activate_roadmap", agent() | key, **activate) == link
    assert await ok(client, "activate_roadmap", auth() | key, **activate) == started


async def test_a_change_waits_for_approval(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    goal = await new_goal(client, catalogue)
    decide(core, monkeypatch, "approval")
    waiting = await ok(client, "update_goal", agent(), goal_id=goal, status="paused")
    assert (waiting["status"], waiting["approval_id"]) == ("pending_approval", "approval-1")
    assert (await client.get(f"/api/v1/goals/{goal}", headers=auth())).json()["status"] == "active"


async def test_a_right_that_is_missing_is_refused(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    reader = auth(scope="masir.goals:read")
    assert "forbidden" in await error(client, "update_goal", reader, goal_id=goal, weekly_hours=6)
    assert "forbidden" in await error(client, "remove_my_skill", reader, skill_id=goal)
    assert "unauthenticated" in await error(client, "list_goals", {})


async def test_what_only_a_person_may_do_stays_theirs(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    roadmap = await new_roadmap(client, await new_goal(client, catalogue), activate=False)
    page = f"https://masir.test/roadmaps/{roadmap['id']}"
    answer = await ok(client, "activate_roadmap", agent(), roadmap_id=roadmap["id"])
    assert (answer["status"], answer["link"]) == ("needs_person", page)
    assert (await client.get(f"/api/v1/roadmaps/{roadmap['id']}", headers=auth())).json()["status"] == "draft"
    done = await ok(client, "activate_roadmap", roadmap_id=roadmap["id"])  # the person's own token
    assert done["result"]["status"] == "active"


async def test_a_critical_action_only_gives_the_page(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    for headers in (auth(), agent()):
        answer = await ok(client, "delete_goal", headers, goal_id=goal)
        assert (answer["status"], answer["link"]) == ("needs_person", f"https://masir.test/goals/{goal}")
        assert (await ok(client, "delete_my_data", headers))["link"] == "https://masir.test/account"
    assert (await client.get(f"/api/v1/goals/{goal}", headers=auth())).status_code == 200
    code = await ok(client, "join_study_group", code="ABCD-EFGH")
    assert "ABCD-EFGH" not in str(code)  # an invitation is a key: it does not travel on


def test_only_approved_scopes_are_open_to_assistants() -> None:
    opened = {one["name"]: one for one in manifest()["scopes"] if one.get("agent")}
    today = {"masir.roles:read", "masir.goals:read", "masir.goals:write"}
    assert today <= opened.keys() <= today | OURS_ONLY
    assert all(one.get("outside") is False for name, one in opened.items() if name in OURS_ONLY)


SAMPLES: dict[str, Any] = {
    "year": 1405, "week": 40, "month": 9, "swap": [0, 1], "rating": 4, "title": "SQL", "front": "?", "back": "!",
}  # fmt: skip


def sample(name: str, schema: dict[str, Any]) -> Any:
    if name in SAMPLES:
        return SAMPLES[name]
    if schema.get("minItems") and "enum" in schema.get("items", {}):
        return schema["items"]["enum"][:1]
    if name.endswith("_id") or schema.get("format") == "uuid":
        return "00000000-0000-4000-8000-000000000001"
    if "enum" in schema:
        return schema["enum"][0]
    kinds = {"boolean": True, "integer": 1, "number": 1, "array": [], "object": {}}
    return kinds.get(schema.get("type", "string"), "https://example.test/" if "url" in name else "text")


async def test_every_closed_tool_gives_the_page_and_what_to_fill_in(
    client: httpx.AsyncClient, core: FakeCore, db: None
) -> None:
    """With exactly the scopes assistants have today: nothing is asked of Core, read or changed."""
    listed = {tool["name"]: tool["inputSchema"] for tool in (await rpc(client, "tools/list")).json()["result"]["tools"]}
    held = AGENT_SCOPES - OURS_ONLY
    closed = [action for action in ACTIONS if not acts_for_assistants(action) or scope_of(action) not in held]
    assert {scope_of(action) for action in closed} >= OURS_ONLY
    headers = agent(scope=" ".join(sorted(held)))
    for action in closed:
        schema = listed[action.name]
        given = {name: sample(name, schema["properties"][name]) for name in schema.get("required", [])}
        core.calls.clear()
        answer = await ok(client, action.name, headers, **given)
        assert answer["status"] == "needs_person", action.name
        assert answer["link"].startswith("https://masir.test/"), action.name
        assert "{" not in answer["link"], action.name
        assert answer["to_fill_in"].keys() == given.keys() - {"code"}, action.name
        assert not [path for _, path, _ in core.calls if path in ("/policies/check", "/approvals")], action.name


async def ours(client: httpx.AsyncClient, path: str) -> str:
    response = await client.get(f"/api/v1{path}", headers=auth())
    assert response.status_code == 200, response.text
    return response.text


async def made(client: httpx.AsyncClient, path: str, body: dict[str, Any]) -> Any:
    response = await client.post(f"/api/v1{path}", json=body, headers=auth())
    assert response.status_code in (200, 201), response.text
    return response.json()


Case = tuple[str, dict[str, Any], str]


async def a_library_item(client: httpx.AsyncClient, catalogue: Catalogue) -> Case:
    item = await made(client, "/me/library", {"title": "Fluent Python", "notes": "chapter 1"})
    return "update_library_item", {"item_id": item["id"], "progress": 40}, f"/me/library/{item['id']}"


async def a_card(client: httpx.AsyncClient, catalogue: Catalogue) -> Case:
    item = await made(client, "/me/library", {"title": "Fluent Python"})
    card = {"item_id": item["id"], "question": "What is a list?", "answer": "A row of things"}
    return "add_card", card, f"/me/library/{item['id']}/cards"


async def a_task(client: httpx.AsyncClient, catalogue: Catalogue) -> Case:
    await new_roadmap(client, await new_goal(client, catalogue))
    year, number = week().split("/")
    task = await made(client, f"/weekly-plans/{year}/{number}/tasks", {"title": "Read chapter 2", "estimated_hours": 1})
    [own] = [one for one in task["tasks"] if one["title"] == "Read chapter 2"] if "tasks" in task else [task]
    return (
        "remove_weekly_task",
        {"year": int(year), "week": int(number), "task_id": own["id"]},
        f"/weekly-plans/{week()}",
    )


async def a_step(client: httpx.AsyncClient, catalogue: Catalogue) -> Case:
    roadmap = await new_roadmap(client, await new_goal(client, catalogue))
    where = {"roadmap_id": roadmap["id"], "milestone_id": roadmap["milestones"][0]["id"]}
    return "update_milestone", {**where, "title": "Queries first"}, f"/roadmaps/{roadmap['id']}"


async def a_skill(client: httpx.AsyncClient, catalogue: Catalogue) -> Case:
    skill = {"skill_id": str(catalogue.skills["SQL"]), "level": 1}
    await made(client, "/me/skills", {"skills": [skill]})
    return "rate_my_skills", {"skills": [{**skill, "level": 3}]}, "/me/skills"


async def a_study_group(client: httpx.AsyncClient, catalogue: Catalogue) -> Case:
    await made(client, "/me/study-groups", {"name": "Evening SQL"})
    [group] = json.loads(await ours(client, "/me/study-groups"))
    topic = {"group_id": group["id"], "title": "Window functions", "due_on": date.today().isoformat()}
    return "add_group_topic", topic, "/me/study-groups"


async def a_reminder(client: httpx.AsyncClient, catalogue: Catalogue) -> Case:
    return "update_reminder_settings", {"midweek_enabled": False}, "/me/settings/notifications"


@pytest.mark.parametrize("prepare", [a_library_item, a_card, a_task, a_step, a_skill, a_study_group, a_reminder])
async def test_an_opened_group_is_only_for_our_assistant_and_its_person(
    prepare: Callable[[httpx.AsyncClient, Catalogue], Awaitable[Case]],
    client: httpx.AsyncClient,
    core: FakeCore,
    catalogue: Catalogue,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tool, given, page = await prepare(client, catalogue)
    action = next(one for one in ACTIONS if one.name == tool)
    assert tool in OPENED
    assert person_only(action)
    before = await ours(client, page)

    decide(core, monkeypatch, "allow", "approval-1")
    for app in (
        outside_app(),
        auth(aud="resana", act={"sub": "agt_app_1"}, azp="app_1"),
        agent(act={"sub": "resana-core"}, azp="key_1"),
    ):
        assert "own assistant" in await error(client, tool, app, **given)
    assert await ours(client, page) == before

    result = await call(client, tool, agent("omid"), **given)  # somebody else's assistant
    # these two take no id to aim at: they change omid's own
    assert result.get("isError") or tool in ("rate_my_skills", "update_reminder_settings")
    assert await ours(client, page) == before

    decide(core, monkeypatch, "approval")
    for _ in range(2):  # asked, refused by the person, and asked again: Core has no approval to give
        assert (await ok(client, tool, agent(), **given))["status"] == "pending_approval"
    decide(core, monkeypatch, "deny")
    assert "forbidden" in await error(client, tool, agent(), **given)
    core.status["/policies"] = 500
    assert "unavailable" in await error(client, tool, agent(), **given)
    core.status.clear()
    assert await ours(client, page) == before

    decide(core, monkeypatch, "allow", "approval-1")
    done = await ok(client, tool, agent(), **given)
    assert done["status"] == "ok"
    assert await ours(client, page) != before
    sent = core.sent("/policies/check")[-1]
    assert sent["arguments"] == given
    assert (sent["action"], sent["tool_class"], sent["subject"]) == (tool, action.kind, "sara")


async def test_what_reaches_others_needs_a_yes_even_from_an_agent_that_acts_alone(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    tool, given, page = await a_study_group(client, catalogue)
    before = await ours(client, page)
    decide(core, monkeypatch, "allow")  # by its settings, without an approval
    answer = await ok(client, tool, agent(), **given)
    assert (answer["status"], answer["to_fill_in"]) == ("needs_person", given)
    assert await ours(client, page) == before


async def test_the_way_through_a_tool_opens_nothing_else(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    item = await made(client, "/me/library", {"title": "Fluent Python"})
    assert (await ok(client, "get_library_item", agent(), item_id=item["id"]))["result"]["title"] == "Fluent Python"
    # the same token straight at the same routes, also right after a tool was let through
    for method, path in (("GET", f"/me/library/{item['id']}"), ("GET", "/me/cards"), ("GET", "/me/study-groups")):
        assert (await client.request(method, f"/api/v1{path}", headers=agent())).status_code == 403
    with (
        pytest.raises(ValueError, match="own assistant"),
        passed_the_gate(Principal(sub="sara", kind="agent", agent="x")),
    ):
        pass


async def test_an_edit_cannot_finish_a_step_without_a_yes(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    tool, given, page = await a_step(client, catalogue)
    before = await ours(client, page)
    assert "status" in await error(client, tool, agent(), **{**given, "status": "completed"})
    assert await ours(client, page) == before


async def test_the_approval_holds_exactly_what_was_asked(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    decide(core, monkeypatch, "approval")
    given = {"title": "SQL book", "url": "https://book.example"}  # Masir itself would write the address with a slash
    assert (await ok(client, "add_library_item", agent(), **given))["status"] == "pending_approval"
    question, request = core.sent("/policies/check")[-1], core.sent("/approvals")[-1]
    assert question["arguments"] == request["payload"] == given
    assert "payload" not in question
    assert "SQL book" in request["summary"]  # the words for the person
    assert question["run_id"] == "run-1"


async def test_an_organisation_reads_its_cohorts_and_changes_none(
    client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue
) -> None:
    core.relations["org-1", "negar"] = "admin"
    made_by_admin = {"name": "Autumn", "capacity": 20, "valid_days": 30}
    response = await client.post("/api/v1/org/cohorts", json=made_by_admin, headers=auth("negar", org="org-1"))
    assert response.status_code == 201, response.text
    cohort = response.json()["id"]
    listed = await ok(client, "list_organization_cohorts", agent("negar", org_id="org-1"))
    assert [one["id"] for one in listed["result"]] == [cohort]
    totals = await ok(client, "get_cohort_progress", agent("negar", org_id="org-1"), cohort_id=cohort)
    assert totals["result"]["k_anonymity_satisfied"] is False  # nothing below ten members, for an assistant too
    for tool, given in (("list_organization_cohorts", {}), ("list_cohort_members", {"cohort_id": cohort})):
        assert "forbidden" in await error(client, tool, agent("omid", org_id="org-1"), **given)  # not an admin
        assert "own assistant" in await error(client, tool, outside_app("negar", org_id="org-1"), **given)
    for tool in ("close_cohort", "change_cohort_sharing", "leave_cohort"):
        extra = {"share_level": "individual"} if tool == "change_cohort_sharing" else {}
        answer = await ok(client, tool, agent("negar", org_id="org-1"), cohort_id=cohort, **extra)
        assert answer["status"] == "needs_person", tool
    again = await client.get("/api/v1/org/cohorts", headers=auth("negar", org="org-1"))
    assert again.json()[0]["status"] == "active"


OUTSIDE = ["", ".", "..", "../", "..%2f", "%2e%2e%2f", "a/b", "a\\b", "a?b", "a#b", "a b", "x/../../me", "x\n"]


async def test_no_id_leads_a_tool_to_another_address(
    client: httpx.AsyncClient, core: FakeCore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The value is refused by name, before anybody is asked to agree and before any route is called."""
    reached: list[Any] = []

    async def seen(*given: Any, **_: Any) -> None:
        reached.append(given)

    async def sara(*_: Any) -> Principal:
        return Principal(sub="sara", scopes=frozenset(AGENT_SCOPES), kind="agent", agent="resana", assistant=True)

    with_ids = [
        (action, names) for action in ACTIONS if (names := [f.name for f in inputs(action) if f.place == "path"])
    ]
    assert len(with_ids) > 40
    with monkeypatch.context() as patched:
        patched.setattr(actions, "caller", sara)
        patched.setattr(actions, "outward_gate", seen)
        patched.setattr(actions, "answers_first", seen)
        for action, names in with_ids:
            for name in names:
                for value in OUTSIDE:
                    with pytest.raises(ToolError, match=f"invalid-field: {name} "):
                        await actions.run(action, None, dict.fromkeys(names, "a-1") | {name: value})  # type: ignore[arg-type]
        assert not reached
    decide(core, monkeypatch, "allow")
    assert "slug" in await error(client, "get_role", agent(), slug="x/../../me")
    assert actions.in_address("id", "job:9b-1_x.2") == "job%3A9b-1_x.2"


async def test_library_progress_omits_private_fields_and_counts_every_matched_item(
    client: httpx.AsyncClient, db: None
) -> None:
    for i in range(21):
        await made(
            client,
            "/me/library",
            {
                "title": f"Study {i:02}",
                "author": "رابرت سجویک",
                "progress": (0, 40, 100)[i % 3],
                "notes": "PRIVATE-LIBRARY-NOTE",
                "url": "https://private.example.test/reading",
            },
        )
    for part, size in ((1, 20), (2, 1)):
        result = await ok(client, "list_my_library", agent(), progress_only=True, sort="title", part=part)
        assert result["progress"] == {
            "total": 21,
            "not_started": 7,
            "in_progress": 7,
            "finished": 7,
            "part": part,
            "page_size": 20,
        }
        assert len(result["result"]) == size
        assert all(set(row) == {"title", "author", "progress", "format"} for row in result["result"])
        assert result["result"][0]["title"] == ("Study 00" if part == 1 else "Study 20")
        assert "PRIVATE-LIBRARY" not in str(result) and "private.example.test" not in str(result)
        assert ("more" in result) == (part == 1)

    filtered = await ok(client, "list_my_library", agent(), progress_only=True, state="finished")
    assert filtered["progress"]["finished"] == filtered["progress"]["total"] == 7
    empty = await ok(client, "list_my_library", agent("omid"), progress_only=True)
    assert empty["result"] == [] and empty["progress"]["total"] == 0
    # The original full-text tool is unchanged for an explicit private lookup.
    full = await ok(client, "list_my_library", agent(), sort="title")
    assert full["result"][0]["notes"] == "PRIVATE-LIBRARY-NOTE"
    assert "progress" not in full


async def test_quiet_hours_tool_distinguishes_silence_from_scheduling(client: httpx.AsyncClient) -> None:
    listed = (await rpc(client, "tools/list")).json()["result"]["tools"]
    tool = next(entry for entry in listed if entry["name"] == "update_reminder_settings")
    description = tool["description"]
    assert "quiet hours" in description and "سکوت" in description
    assert description.index("quiet_hours_start") < description.index("quiet_hours_end")
    assert "HH:MM" in description and "offset" in description
    fields = tool["inputSchema"]["properties"]
    for key, persian in (("quiet_hours_start", "آغاز"), ("quiet_hours_end", "پایان")):
        hint = fields[key]["description"]
        assert "HH:MM" in hint and persian in hint
        assert key not in tool["inputSchema"].get("required", [])
        [clock] = [part for part in fields[key]["anyOf"] if part["type"] != "null"]
        assert clock["type"] == "string" and "format" not in clock
        assert clock["minLength"] == clock["maxLength"] == 5
        pattern = clock["pattern"]
        assert pattern.startswith("^") and pattern.endswith("$")
        for valid in ("00:00", "09:05", "18:42", "23:59"):
            assert re.search(pattern, valid)
        for invalid in ("8:05", "۲۲:۱۵", "24:00", "22:60", "09:00:00", "09:00Z", "09:00+03:30"):
            assert not re.search(pattern, invalid)
    for key in ("weekly_plan_time", "midweek_time", "summary_time"):
        assert any(part.get("format") == "time" for part in fields[key]["anyOf"])


async def test_quiet_hours_accept_a_whole_minute_from_an_existing_client(
    client: httpx.AsyncClient, core: FakeCore, monkeypatch: pytest.MonkeyPatch
) -> None:
    decide(core, monkeypatch, "allow")
    page = "/api/v1/me/settings/notifications"
    saved = await client.put(
        page, headers=auth(), json={"quiet_hours_start": "23:59:00", "quiet_hours_end": "06:15:30"}
    )
    assert saved.status_code == 200
    before = saved.json()
    assert before["quiet_hours_end"] == "06:15:30"
    for key, clock in (("quiet_hours_start", "00:00:00"), ("quiet_hours_end", "23:59:00")):
        changes = {key: clock}
        result = await ok(client, "update_reminder_settings", agent(), **changes)
        assert core.sent("/policies/check")[-1]["arguments"] == changes
        expected = {**before, **changes}
        assert result["result"] == {k: v for k, v in expected.items() if k != "user_id"}
        assert (await client.get(page, headers=auth())).json() == expected
        before = expected


@pytest.mark.parametrize("key", ["quiet_hours_start", "quiet_hours_end"])
async def test_invalid_quiet_hours_leave_all_reminders_untouched(
    client: httpx.AsyncClient, core: FakeCore, monkeypatch: pytest.MonkeyPatch, key: str
) -> None:
    decide(core, monkeypatch, "allow")
    page = "/api/v1/me/settings/notifications"
    before = (await client.get(page, headers=auth())).json()
    changes = {"quiet_hours_start": "19:15", "quiet_hours_end": "07:05", "midweek_enabled": False}
    for invalid in (
        "24:00",
        "22:60",
        "8:05",
        "08:05:01",
        "08:05:00.1",
        "08:05Z",
        "08:05:00+03:30",
        "08:05-03:30",
        "۰۸:۰۵",
        " 08:05",
        "08:05\n",
        "",
        3600,
        True,
    ):
        await error(client, "update_reminder_settings", agent(), **{**changes, key: invalid})
    await error(client, "update_reminder_settings", agent(), **changes, quiet_hours_offset="+03:30")
    assert not core.sent("/policies/check") and not core.sent("/approvals")
    assert (await client.get(page, headers=auth())).json() == before


@pytest.mark.parametrize(("start", "end"), [("23:05", "06:45"), ("13:10", "14:25")])
async def test_changing_quiet_hours_preserves_the_reminder_schedule(
    client: httpx.AsyncClient, core: FakeCore, monkeypatch: pytest.MonkeyPatch, start: str, end: str
) -> None:
    decide(core, monkeypatch, "allow")
    page = "/api/v1/me/settings/notifications"
    saved = await client.put(page, headers=auth(), json={"midweek_enabled": False, "weekly_plan_time": "09:35"})
    assert saved.status_code == 200
    expected = {**saved.json(), "quiet_hours_start": start + ":00", "quiet_hours_end": end + ":00"}
    response = await ok(client, "update_reminder_settings", agent(), quiet_hours_start=start, quiet_hours_end=end)
    assert response["status"] == "ok"
    assert (await client.get(page, headers=auth())).json() == expected
    assert response["result"] == {key: value for key, value in expected.items() if key != "user_id"}


async def test_reminder_tools_keep_the_owner_out_of_model_results(
    client: httpx.AsyncClient, core: FakeCore, monkeypatch: pytest.MonkeyPatch
) -> None:
    decide(core, monkeypatch, "allow", "approval-1")
    page = "/api/v1/me/settings/notifications"
    for name, changes in (
        ("get_reminder_settings", {}),
        ("update_reminder_settings", {"quiet_hours_start": "22:00", "quiet_hours_end": "08:00"}),
    ):
        response = await ok(client, name, agent(), **changes)
        assert response["status"] == "ok"
        settings = (await client.get(page, headers=auth())).json()
        owner = settings.pop("user_id")
        assert owner and owner not in json.dumps(response)
        assert response["result"] == settings
        if changes:
            assert settings["quiet_hours_start"] == "22:00:00"
            assert settings["quiet_hours_end"] == "08:00:00"
