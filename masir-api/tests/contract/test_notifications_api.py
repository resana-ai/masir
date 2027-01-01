"""Reminder settings, connections, and reminders going through Core."""

from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select

from masir_api.database import session_scope
from masir_api.models import NudgeSettings, UserNotification
from masir_api.workers.nudge_worker import compute_next_occurrence, tick
from tests.support import Catalogue, FakeCore, auth, new_goal, new_roadmap

URL = "/api/v1/me/settings/notifications"


async def test_get_and_update_notification_settings(client: httpx.AsyncClient) -> None:
    data = (await client.get(URL, headers=auth())).json()
    assert data["channel"] in ["bale", "telegram", "email", "sms", "push", "in_app"]
    assert data["weekly_plan_weekday"] == 0  # Saturday
    assert data["backoff_mode"] == "normal"
    assert data["sms_enabled"] is False

    change = {"channel": "telegram", "midweek_enabled": False, "quiet_hours_start": "23:00:00"}
    updated = await client.put(URL, json=change, headers=auth())
    assert updated.status_code == 200
    assert updated.json()["channel"] == "telegram"
    stored = (await client.get(URL, headers=auth())).json()
    assert stored["midweek_enabled"] is False
    assert stored["quiet_hours_start"] == "23:00:00"
    assert (await client.get(URL, headers=auth("omid"))).json()["midweek_enabled"] is True


async def test_unknown_time_zone(client: httpx.AsyncClient) -> None:
    assert (await client.put(URL, json={"timezone": "Mars/Base"}, headers=auth())).status_code == 422


async def test_pause_and_resume_notifications(client: httpx.AsyncClient) -> None:
    assert (await client.post(f"{URL}/pause", headers=auth())).json()["is_paused"] is True
    assert (await client.get(URL, headers=auth())).json()["is_paused"] is True
    assert (await client.post(f"{URL}/resume", headers=auth())).json()["is_paused"] is False


async def test_connections_are_off_until_the_person_turns_them_on(client: httpx.AsyncClient) -> None:
    listed = (await client.get("/api/v1/me/connections", headers=auth())).json()
    assert {c["kind"]: c["enabled"] for c in listed} == dict.fromkeys(["tavan", "tajrobe", "sohbat", "jaryan"], False)
    on = await client.put("/api/v1/me/connections/tavan", json={"enabled": True}, headers=auth())
    assert on.json()["enabled"] is True
    assert (
        await client.put("/api/v1/me/connections/github", json={"enabled": True}, headers=auth())
    ).status_code == 422


@pytest.fixture
async def saturday(client: httpx.AsyncClient, catalogue: Catalogue) -> datetime:
    """Somebody who follows a roadmap, and the time their weekly reminder is due."""
    await new_roadmap(client, await new_goal(client, catalogue))
    async with session_scope() as session:
        session.add(NudgeSettings(user_id="sara"))
        await session.commit()
        settings = await session.get_one(NudgeSettings, "sara")
    due = compute_next_occurrence(
        datetime.now(UTC), settings.timezone, settings.weekly_plan_weekday, settings.weekly_plan_time
    )
    return due + timedelta(minutes=5)


async def send(now: datetime) -> int:
    async with session_scope() as session:
        return await tick(session, now)


async def test_a_reminder_is_sent_once_through_core(core: FakeCore, saturday: datetime) -> None:
    assert await send(saturday) == 1
    assert await send(saturday + timedelta(minutes=15)) == 0
    [message] = core.sent("/notifications")
    assert message["topic"] == "learning"
    assert message["recipient"] == {"user_id": "sara"}
    assert message["data"]["link"] == "https://masir.test/week"
    async with session_scope() as session:
        [row] = (
            await session.scalars(UserNotification.__table__.select().with_only_columns(UserNotification.status))
        ).all()
    assert row == "sent"


async def test_a_refused_reminder_is_tried_again(core: FakeCore, saturday: datetime) -> None:
    core.status["/notifications"] = 422
    assert await send(saturday) == 0
    core.status.clear()
    assert await send(saturday + timedelta(minutes=15)) == 1


async def test_a_reminder_core_could_not_address_is_not_counted_as_sent(core: FakeCore, saturday: datetime) -> None:
    core.delivery = "skipped"
    assert await send(saturday) == 0
    async with session_scope() as session:
        row = (await session.scalars(select(UserNotification))).one()
    assert (row.status, row.failure_reason) == ("failed", "not_delivered")


async def test_no_reminder_outside_its_time_or_when_paused(
    client: httpx.AsyncClient, core: FakeCore, saturday: datetime
) -> None:
    assert await send(saturday - timedelta(hours=1)) == 0
    await client.post(f"{URL}/pause", headers=auth())
    assert await send(saturday) == 0
    assert core.sent("/notifications") == []
