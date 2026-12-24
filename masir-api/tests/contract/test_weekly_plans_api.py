"""Jalali weekly plans, busy weeks, reflections and the calendar feed."""

from datetime import date, timedelta
from uuid import uuid4

import httpx
import pytest

from masir_api.models import WeeklyPlan
from masir_api.services.weekly_service import plan_response
from masir_api.utils.jalali import get_jalali_week_info, get_week_saturday_and_friday
from tests.support import Catalogue, auth, new_goal, new_roadmap, week

URL = f"/api/v1/weekly-plans/{week()}"


@pytest.fixture
async def goal(client: httpx.AsyncClient, catalogue: Catalogue) -> str:
    goal = await new_goal(client, catalogue)
    await new_roadmap(client, goal)
    return goal


async def test_get_weekly_plan(client: httpx.AsyncClient, goal: str) -> None:
    data = (await client.get(URL, headers=auth())).json()
    assert (data["week_year"], data["week_number"], data["week_code"]) == get_jalali_week_info(date.today())
    assert date.fromisoformat(data["start_date"]).weekday() == 5  # Saturday
    assert date.fromisoformat(data["end_date"]) - date.fromisoformat(data["start_date"]) == timedelta(days=6)
    assert data["tasks"]
    assert sum(task["estimated_hours"] for task in data["tasks"]) <= data["target_hours"]
    assert (await client.get(URL, headers=auth())).json()["id"] == data["id"]


async def test_no_goal_no_plan(client: httpx.AsyncClient) -> None:
    assert (await client.get(URL, headers=auth())).status_code == 404


async def test_invalid_week_number(client: httpx.AsyncClient) -> None:
    assert (await client.get("/api/v1/weekly-plans/1405/60", headers=auth())).status_code == 422


async def test_complete_weekly_task(client: httpx.AsyncClient, goal: str) -> None:
    task = (await client.get(URL, headers=auth())).json()["tasks"][0]
    done = await client.post(
        f"{URL}/tasks/{task['id']}/complete", json={"status": "completed", "actual_minutes": 90}, headers=auth()
    )
    assert (done.status_code, done.json()["status"], done.json()["actual_minutes"]) == (200, "completed", 90)
    assert (await client.get(URL, headers=auth())).json()["completed_hours"] == 1.5


async def test_unknown_task(client: httpx.AsyncClient, goal: str) -> None:
    await client.get(URL, headers=auth())
    url = f"{URL}/tasks/{uuid4()}/complete"
    assert (await client.post(url, json={"status": "completed"}, headers=auth())).status_code == 404


async def test_mark_week_busy(client: httpx.AsyncClient, goal: str) -> None:
    url = f"/api/v1/weekly-plans/{week(1)}"
    normal = (await client.get(url, headers=auth())).json()["target_hours"]
    body = {"capacity_percentage": 25, "reason": "travel"}
    data = (await client.post(f"{url}/busy", json=body, headers=auth())).json()
    assert data["week_updated"] is True
    assert "roadmap_adjusted" in data
    plan = (await client.get(url, headers=auth())).json()
    assert (plan["status"], plan["capacity_percentage"], plan["target_hours"]) == ("busy", 25, normal / 4)
    [period] = (await client.get(f"/api/v1/goals/{goal}/busy-periods", headers=auth())).json()
    assert (period["reason"], period["capacity_percentage"]) == ("travel", 25)


def test_nowruz_is_suggested_and_not_applied() -> None:
    nowruz = date(date.today().year + 1, 3, 21)
    saturday, friday = get_week_saturday_and_friday(nowruz)
    year, number, _ = get_jalali_week_info(nowruz)
    plan = WeeklyPlan(
        id=uuid4(),
        goal_id=uuid4(),
        week_year=year,
        week_number=number,
        start_date=saturday,
        end_date=friday,
        status="active",
        capacity_percentage=100,
        target_hours=10,
        completed_hours=0,
        tasks=[],
    )
    view = plan_response(plan)
    assert view.suggested_busy is not None
    assert view.suggested_busy.reason == "nowruz"
    assert (view.capacity_percentage, view.target_hours) == (100, 10)


async def test_far_weeks_are_not_planned(client: httpx.AsyncClient, goal: str) -> None:
    assert (await client.get(f"/api/v1/weekly-plans/{week(12)}", headers=auth())).status_code == 422


async def test_record_weekly_reflection(client: httpx.AsyncClient, goal: str) -> None:
    note = "پیشرفت خوبی در درک مفاهیم داشتم"
    body = {"reflection_difficulty": "normal", "reflection_note": note}
    data = (await client.post(f"{URL}/reflection", json=body, headers=auth())).json()
    assert (data["reflection_difficulty"], data["reflection_note"]) == ("normal", note)


async def test_adaptive_review_without_a_reason(client: httpx.AsyncClient, goal: str) -> None:
    data = (await client.get("/api/v1/weekly-plans/adaptive-review", headers=auth())).json()
    assert data["should_replan"] is False


async def test_calendar_feed(client: httpx.AsyncClient, goal: str) -> None:
    await client.get(URL, headers=auth())
    created = (await client.post("/api/v1/me/calendar-feed", headers=auth())).json()
    path = httpx.URL(created["url"]).path
    feed = await client.get(path)
    assert feed.status_code == 200
    assert "text/calendar" in feed.headers["content-type"]
    assert feed.text.startswith("BEGIN:VCALENDAR\r\n")
    assert feed.text.rstrip().endswith("END:VCALENDAR")
    assert "BEGIN:VEVENT" in feed.text
    assert "sara" not in feed.text
    # a new address stops the old one
    await client.post("/api/v1/me/calendar-feed", headers=auth())
    assert (await client.get(path)).status_code == 401
    assert (await client.delete("/api/v1/me/calendar-feed", headers=auth())).status_code == 204


async def test_calendar_feed_with_invalid_token(client: httpx.AsyncClient) -> None:
    assert (await client.get("/api/v1/calendar/feed/malformed-invalid-token.ics")).status_code == 401
