"""Every tool of the manifest is called once with real values, so that none points at a route that is not there."""

import asyncio
import json
from datetime import UTC, date, datetime, timedelta
from itertools import count
from typing import Any

import httpx
import jdatetime
import pytest

from masir_api.database import session_scope
from masir_api.mcp.actions import ACTIONS, API, Action, acts_for_assistants, inputs, tools
from masir_api.models import Exercise, ExerciseSkill
from masir_api.services import adapt_service, course_link
from masir_api.services.card_service import today
from masir_api.sources.http import Reader
from tests.integration.test_agent_actions import decide
from tests.integration.test_mcp_server import call
from tests.support import Catalogue, FakeCore, agent, auth, manifest, week, week_code

ORG = "org-1"
BY_NAME = {action.name: action for action in ACTIONS}


class Everything:
    """Calls tools as Resana's assistant with the person's yes, and remembers which ones."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self.client = client
        self.keys = count()
        self.used: set[str] = set()
        self.only_links: set[str] = set()

    async def __call__(self, tool: str, who: str = "sara", org: str | None = None, **given: Any) -> Any:
        self.used.add(tool)
        # as Core sends it: the next try after an unknown result carries the same key
        headers = agent(who, org_id=org) | {"Idempotency-Key": f"key-{next(self.keys)}"}
        answer = await call(self.client, tool, headers, **given)
        if tools()[tool] != "read":
            assert await call(self.client, tool, headers, **given) == answer, f"{tool} acted twice"
        text = answer["content"][0]["text"]
        assert not answer.get("isError"), f"{tool}: {text}"
        found = json.loads(text)
        if (action := BY_NAME.get(tool)) is None:
            return found
        if acts_for_assistants(action):
            assert found["status"] == "ok", f"{tool}: {text}"
            return found["result"]
        assert found["status"] == "needs_person", f"{tool}: {text}"
        self.only_links.add(tool)
        return await self._on_the_page(action, given, auth(who, org=org))

    async def _on_the_page(self, action: Action, given: dict[str, Any], headers: dict[str, str]) -> Any:
        """The tool only gives a link: what it told the person to fill in has to work at the page's own route."""
        parts: dict[str, dict[str, Any]] = {"path": {}, "query": {}, "body": {}}
        for field in inputs(action):
            if field.name in given:
                parts[field.place][field.source] = given[field.name]
        method, path = action.route.split(" ", 1)
        response = await self.client.request(
            method, API + path.format(**parts["path"]), params=parts["query"], json=parts["body"] or None, headers=headers
        )
        assert response.status_code < 400, f"{action.name}: {response.status_code} {response.text}"
        return response.json() if response.content else None


def course_page(request: httpx.Request) -> httpx.Response:
    robots = request.url.path == "/robots.txt"
    return httpx.Response(200, text="User-agent: *\nDisallow:" if robots else "<title>Learning SQL</title><p>text</p>")


@pytest.fixture
async def exercise(catalogue: Catalogue) -> str:
    async with session_scope() as session:
        row = Exercise(
            source="quera",
            external_id="1",
            title="Two numbers",
            url="https://quera.org/problemset/1",
            level="easy",
            topics=["python"],
            read_at=datetime.now(UTC),
            skill_tags=[ExerciseSkill(skill_id=catalogue.skills["Python"])],
        )
        session.add(row)
        await session.commit()
        return str(row.id)


async def test_every_tool_of_the_manifest_reaches_its_route(
    client: httpx.AsyncClient,
    core: FakeCore,
    catalogue: Catalogue,
    exercise: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    decide(core, monkeypatch, "allow", "approval-1")
    core.users["sara"] = {"id": "sara", "name": "Sara", "orgs": [{"id": ORG, "name": "Alborz University"}]}
    monkeypatch.setattr(course_link, "make_reader", lambda: Reader(httpx.MockTransport(course_page), pause=0))
    holiday = date.today() + timedelta(weeks=2)
    monkeypatch.setattr(
        adapt_service, "holidays_between", lambda start, end: [(holiday, "bahman22")] if start <= holiday <= end else []
    )
    use = Everything(client)
    role, sql, _, power = (
        str(one) for one in (catalogue.role, *(catalogue.skills[name] for name in ("SQL", "Python", "Power BI")))
    )
    courses = {name: str(one) for name, one in catalogue.resources.items()}

    # roles, skills and the goal
    await use("list_roles", q="Data")
    await use("get_role", slug="data-analyst")
    await use("list_role_openings", role_id=role)
    await use("get_market_demand", role="data-analyst")
    await use("get_labour_market")
    await use("compare_career_paths", role_id=[role, str(catalogue.other_role)])
    await use("search_skills", q="SQL")
    await use("get_skill_levels", skill_id=sql)
    await use("rate_my_skills", skills=[{"skill_id": sql, "level": 1}, {"skill_id": power, "level": 1}])
    await use("remove_my_skill", skill_id=power)
    assert len((await use("list_my_skills"))["user_skills"]) == 1
    await use("suggest_skills_from_profile")
    plan = await use("create_career_plan", role="data-analyst", weekly_hours=8)
    goal, roadmap = plan["goal_id"], plan["roadmap_id"]
    await use("list_goals")
    await use("get_goal", goal_id=goal)
    await use("update_goal", goal_id=goal, weekly_hours=9)
    await use("get_goal_opportunities", goal_id=goal)
    await use("get_skill_gaps")
    assert (await use("search_records", q="Analyst"))["total"] > 0
    await use("get_readiness", goal_id=goal)
    await use("get_readiness_history", goal_id=goal)

    # the roadmap and its steps
    job = (await use("make_roadmap", goal_id=goal, mode="simple"))["job_id"]
    while (await use("get_roadmap_job", job_id=job))["status"] in ("queued", "running"):
        await asyncio.sleep(0.1)
    await use("cancel_roadmap_job", job_id=job)  # it was ready already, so it stays
    assert len(await use("list_roadmaps")) == 2
    await use("activate_roadmap", roadmap_id=roadmap)
    steps = sorted((await use("get_roadmap", roadmap_id=roadmap))["milestones"], key=lambda one: one["sequence_order"])
    step = steps[0]["id"]
    await use("update_milestone", roadmap_id=roadmap, milestone_id=step, title="Queries first")
    await use("move_milestone", roadmap_id=roadmap, from_sequence_order=1, to_sequence_order=1)
    project = steps[0]["practice_projects"][0]["id"]
    await use("save_project_work", project_id=project, done=[], self_check={"works": 1})
    await use("list_step_courses", milestone_id=step)
    await use("add_course_to_plan", course_id=courses["Power BI"])
    await use(
        "remove_course_from_step", milestone_id=step, course_id=steps[0]["learning_resources"][0]["resource_id"]
    )
    assert (await use("find_exercises", topic="python"))["total"] == 1
    await use("add_step_exercise", milestone_id=step, exercise_id=exercise)
    await use("mark_step_exercise", milestone_id=step, exercise_id=exercise, done=True)
    assert len(await use("list_step_exercises", milestone_id=step)) == 1
    await use("remove_step_exercise", milestone_id=step, exercise_id=exercise)

    # the week
    year, number = map(int, week().split("/"))
    now = {"year": year, "week": number}
    await use("get_next_steps")
    task = (await use("add_weekly_task", **now, title="Read chapter 2", estimated_hours=1))["id"]
    await use("log_progress", status="done", task_id=task, minutes=30)
    second = (await use("add_weekly_task", **now, title="Read chapter 3", estimated_hours=1))["id"]
    await use("remove_weekly_task", **now, task_id=second)
    await use("log_progress", status="busy_week", week=week_code(3), capacity=25)
    assert await use("list_busy_weeks", goal_id=goal)
    await use("reflect_on_week", **now, reflection_difficulty="normal", reflection_note="A calm week")
    await use("check_plan_pace")
    [change] = [one for one in await use("list_plan_changes", goal_id=goal) if one["kind"] == "holiday"]
    await use("decide_plan_change", change_id=change["id"], accept=True)
    assert (await client.post("/api/v1/me/calendar-feed", headers=auth())).status_code < 300
    await use("turn_off_calendar_link")

    # courses
    await use("find_courses", query="پایتون")
    await use("compare_courses", course_ids=[courses["SQL"], courses["Python"]])
    await use("get_course", course_id=courses["SQL"])
    await use("find_course_alternatives", course_id=courses["SQL"])
    await use("list_course_sites")
    await use("save_course", course_id=courses["SQL"], is_saved=True)
    assert len(await use("list_saved_courses")) == 1
    await use("rate_course", course_id=courses["SQL"], rating=4)
    await use("report_broken_course", course_id=courses["Python"], reason="The page is gone")

    # the library and its cards
    notes = "A join puts the rows of two tables together."
    item = (await use("add_library_item", title="Learning SQL", notes=notes))["id"]
    await use("start_course", course_id=courses["Python"])
    assert (await use("read_course_link", url="https://school.example/sql"))["title"] == "Learning SQL"
    assert len(await use("list_my_library")) == 2
    await use("get_library_item", item_id=item)
    await use("update_library_item", item_id=item, progress=40)
    card = (await use("add_card", item_id=item, question="What is a join?", answer="Rows of two tables"))["id"]
    await use("list_due_cards")
    assert len(await use("list_item_cards", item_id=item)) == 1
    core.chat = json.dumps({"cards": [{"question": "What does a join do?", "answer": "It joins rows", "quote": notes}]})
    assert len(await use("draft_cards", item_id=item)) == 1
    await use("answer_card", card_id=card, known=True)
    await use("remove_card", card_id=card)

    # a finished step, and the month it is in
    await use("complete_milestone", roadmap_id=roadmap, milestone_id=step)
    jalali = jdatetime.date.fromgregorian(date=today())
    month = {"year": jalali.year, "month": jalali.month}
    await use("get_month_review", **month)
    await use("share_month", **month, parts=["milestones"])
    await use("stop_sharing_month", **month)
    await use("remove_library_item", item_id=item)

    # study groups and learning programs
    group = await use("create_study_group", name="Evening SQL")
    await use("join_study_group", who="omid", code=group["code"])
    await use("renew_study_group_code", group_id=group["id"])
    topic = {"title": "Window functions", "due_on": date.today().isoformat()}
    [planned] = (await use("add_group_topic", group_id=group["id"], **topic))["topics"]
    await use("remove_group_topic", group_id=group["id"], topic_id=planned["id"])
    assert len(await use("list_study_groups")) == 1
    await use("leave_study_group", group_id=group["id"])
    core.relations[ORG, "negar"] = "admin"
    admin = {"who": "negar", "org": ORG}
    cohort = await use("create_cohort", **admin, name="Autumn", capacity=20, valid_days=30)
    await use("join_cohort", code=cohort["join_code"], share_level="individual")
    assert len(await use("list_my_cohorts")) == 1
    assert len(await use("list_organization_cohorts", **admin)) == 1
    await use("get_cohort_progress", **admin, cohort_id=cohort["id"])
    assert len(await use("list_cohort_members", **admin, cohort_id=cohort["id"])) == 1
    await use("change_cohort_sharing", cohort_id=cohort["id"], share_level="aggregate_only")
    await use("leave_cohort", cohort_id=cohort["id"])
    await use("close_cohort", **admin, cohort_id=cohort["id"])

    # reminders and the account
    await use("update_reminder_settings", midweek_enabled=False)
    assert (await use("get_reminder_settings"))["midweek_enabled"] is False
    await use("set_connection", kind="tavan", enabled=True)
    await use("list_connections")
    await use("list_skill_evidence")
    await use("get_my_account")
    await use("get_my_plan")
    await use("get_my_limits")
    await use("export_my_data")
    await use("delete_goal", goal_id=goal)
    await use("delete_my_data")

    assert use.used == manifest()["tools"].keys()
    assert use.only_links == {action.name for action in ACTIONS if not acts_for_assistants(action)}
