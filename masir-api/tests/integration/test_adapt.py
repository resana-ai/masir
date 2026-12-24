"""The plan follows real life, and only after the person said yes."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import httpx
import pytest
from sqlalchemy import select

from masir_api.database import session_scope
from masir_api.models import Roadmap, WeeklyPlan
from masir_api.schemas.adapt import CalendarCheckRequest
from masir_api.services import adapt_service
from masir_api.services.adapt_service import busy_times, free_hours, holidays_between
from masir_api.utils.jalali import get_jalali_week_info, get_week_saturday_and_friday
from tests.support import Catalogue, auth, new_goal, new_roadmap, week

TEHRAN = ZoneInfo("Asia/Tehran")
SATURDAY = date(2026, 12, 26)
EVERY_EVENING = {"weekdays": list(range(7)), "start": "18:00", "end": "21:00"}


def calendar(*events: str) -> str:
    body = "".join(f"BEGIN:VEVENT\r\n{event}\r\nEND:VEVENT\r\n" for event in events)
    return f"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//EN\r\n{body}END:VCALENDAR\r\n"


def week_of(ics: str, start: date = SATURDAY) -> float:
    request = CalendarCheckRequest(ics=ics, **EVERY_EVENING)
    end = start + timedelta(days=6)
    first = datetime.combine(start, time(), TEHRAN)
    return free_hours(busy_times(ics, first, first + timedelta(days=7)), start, end, request)


def test_what_a_calendar_leaves_free() -> None:
    assert week_of(calendar()) == 21
    # 15:30 UTC is 19:00 in Tehran
    assert week_of(calendar("UID:1\r\nDTSTART:20261227T153000Z\r\nDTEND:20261227T163000Z")) == 20
    twice = "UID:1\r\nDTSTART:20261227T190000\r\nDTEND:20261227T200000"
    assert week_of(calendar(twice, twice.replace("UID:1", "UID:2"))) == 20  # overlapping events count once
    assert week_of(calendar(f"{twice}\r\nTRANSP:TRANSPARENT")) == 21
    assert week_of(calendar(f"{twice}\r\nSTATUS:CANCELLED")) == 21
    assert week_of(calendar("UID:1\r\nDTSTART;VALUE=DATE:20261227\r\nDTEND;VALUE=DATE:20261229")) == 15


def test_repeated_events_and_their_exceptions() -> None:
    daily = "UID:1\r\nDTSTART:20260101T180000\r\nDTEND:20260101T190000\r\nRRULE:FREQ=DAILY"
    assert week_of(calendar(daily)) == 14
    assert week_of(calendar(f"{daily};UNTIL=20261227T235900Z")) == 19
    assert week_of(calendar(f"{daily}\r\nEXDATE:20261227T180000")) == 15
    longer = "UID:1\r\nRECURRENCE-ID:20261227T180000\r\nDTSTART:20261227T180000\r\nDTEND:20261227T210000"
    assert week_of(calendar(daily, longer)) == 12


def test_holidays_are_the_fixed_ones_and_never_a_friday() -> None:
    names = [name for _, name in holidays_between(date(2027, 3, 20), date(2027, 4, 3))]
    assert names[:2] == ["oil", "nowruz"]
    assert "nature" not in names  # 13 Farvardin 1406 is a Friday
    assert holidays_between(SATURDAY, SATURDAY + timedelta(days=6)) == []


@pytest.fixture
async def goal(client: httpx.AsyncClient, catalogue: Catalogue) -> str:
    goal = await new_goal(client, catalogue)
    await new_roadmap(client, goal)
    return goal


async def test_missed_weeks_extend_the_estimate_once(client: httpx.AsyncClient, goal: str) -> None:
    url = f"/api/v1/goals/{goal}/plan-changes"
    assert [c for c in (await client.get(url, headers=auth())).json() if c["kind"] == "missed"] == []
    saturday, _ = get_week_saturday_and_friday(date.today())
    async with session_scope() as session:
        for back, done in ((1, 1.0), (2, 2.0), (3, 9.0)):
            start = saturday - timedelta(weeks=back)
            year, number, _ = get_jalali_week_info(start)
            session.add(
                WeeklyPlan(
                    user_id="sara", goal_id=goal, week_year=year, week_number=number, start_date=start,
                    end_date=start + timedelta(days=6), status="active", target_hours=10, completed_hours=done,
                )
            )  # fmt: skip
        await session.commit()
    change = next(c for c in (await client.get(url, headers=auth())).json() if c["kind"] == "missed")
    assert (change["before"], change["after"], len(change["details"]["weeks"])) == (17, 2, 2)
    again = next(c for c in (await client.get(url, headers=auth())).json() if c["kind"] == "missed")
    assert again["id"] == change["id"]
    answer = f"/api/v1/plan-changes/{change['id']}/decision"
    assert (await client.post(answer, json={"accept": True}, headers=auth("omid"))).status_code == 404

    async def longest() -> int:
        async with session_scope() as session:
            return int((await session.scalars(select(Roadmap.estimated_weeks_max))).one())

    weeks = await longest()
    for _ in range(2):  # a second click changes nothing
        assert (await client.post(answer, json={"accept": True}, headers=auth())).status_code == 200
    assert await longest() == weeks + 2
    assert (await client.post(answer, json={"accept": False}, headers=auth())).status_code == 409
    assert "missed" not in {c["kind"] for c in (await client.get(url, headers=auth())).json()}


async def test_a_calendar_lightens_a_week_after_a_yes(client: httpx.AsyncClient, goal: str) -> None:
    plan_url = f"/api/v1/weekly-plans/{week(1)}"
    before = (await client.get(plan_url, headers=auth())).json()
    saturday, _ = get_week_saturday_and_friday(date.today() + timedelta(weeks=1))
    begins = datetime.combine(saturday, time(18), TEHRAN).astimezone(UTC)
    ends = begins + timedelta(days=5, hours=3)  # only Friday evening is left
    taken = calendar(f"UID:1\r\nSUMMARY:سفر خصوصی\r\nDTSTART:{begins:%Y%m%dT%H%M%SZ}\r\nDTEND:{ends:%Y%m%dT%H%M%SZ}")
    url = f"/api/v1/goals/{goal}/plan-changes"
    checked = await client.post(f"{url}/calendar", json={"ics": taken, **EVERY_EVENING}, headers=auth())
    assert checked.status_code == 200, checked.text
    assert (len(checked.json()), checked.json()[1]["free_hours"]) == (8, 3)
    listed = await client.get(url, headers=auth())
    assert "سفر" not in listed.text
    wanted = [int(part) for part in week(1).split("/")]  # late in a week, that week too has only three hours left
    change = next(c for c in listed.json() if c["kind"] == "calendar" and [c["week_year"], c["week_number"]] == wanted)
    assert change["after"] == 3
    assert (await client.get(plan_url, headers=auth())).json()["target_hours"] == before["target_hours"]
    answer = f"/api/v1/plan-changes/{change['id']}/decision"
    assert (await client.post(answer, json={"accept": True}, headers=auth())).json()["status"] == "accepted"
    lighter = (await client.get(plan_url, headers=auth())).json()
    assert lighter["target_hours"] == 3
    assert sum(t["estimated_hours"] for t in lighter["tasks"]) <= 3
    assert (await client.post(answer, json={"accept": False}, headers=auth())).json()["status"] == "declined"
    assert (await client.get(plan_url, headers=auth())).json()["target_hours"] == before["target_hours"]


async def test_a_holiday_is_only_a_suggestion(
    client: httpx.AsyncClient, goal: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    day = date.today() + timedelta(weeks=2)
    monkeypatch.setattr(
        adapt_service, "holidays_between", lambda start, end: [(day, "bahman22")] if start <= day <= end else []
    )
    found = (await client.get(f"/api/v1/goals/{goal}/plan-changes", headers=auth())).json()
    assert [(c["kind"], c["before"], c["after"], c["details"]["days"][0]["name"]) for c in found] == [
        ("holiday", 10, 8.5, "bahman22")
    ]
    assert (await client.get(f"/api/v1/weekly-plans/{week(2)}", headers=auth())).json()["target_hours"] == 10
    await client.post(f"/api/v1/plan-changes/{found[0]['id']}/decision", json={"accept": True}, headers=auth())
    assert (await client.get(f"/api/v1/weekly-plans/{week(2)}", headers=auth())).json()["target_hours"] == 8.5


async def test_what_is_not_a_calendar(client: httpx.AsyncClient, goal: str) -> None:
    url = f"/api/v1/goals/{goal}/plan-changes/calendar"
    often = calendar("UID:1\r\nDTSTART:20260101T180000\r\nDURATION:PT1M\r\nRRULE:FREQ=SECONDLY")
    for ics in ("this is a letter, not a calendar", often):
        wrong = await client.post(url, json={"ics": ics, **EVERY_EVENING}, headers=auth())
        assert (wrong.status_code, wrong.json()["type"].rsplit("/", 1)[1]) == (422, "calendar-unreadable")
    backwards = {**EVERY_EVENING, "start": "21:00", "end": "18:00"}
    assert (await client.post(url, json={"ics": calendar(), **backwards}, headers=auth())).status_code == 422
