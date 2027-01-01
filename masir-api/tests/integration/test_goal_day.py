"""A goal uses the calendar day shown in Masir, including at the start of the year."""

from datetime import UTC, datetime, tzinfo

import httpx
import pytest

from masir_api.utils import jalali
from tests.support import Catalogue, auth, new_goal


def set_clock(monkeypatch: pytest.MonkeyPatch, instant: str) -> None:
    fixed = datetime.fromisoformat(instant)

    class Clock:
        @staticmethod
        def now(tz: tzinfo = UTC) -> datetime:
            return fixed.astimezone(tz)

    monkeypatch.setattr(jalali, "datetime", Clock, raising=False)


@pytest.mark.parametrize(
    ("instant", "day"),
    [("2029-12-31T20:29:59Z", "2029-12-31"), ("2029-12-31T20:30:00Z", "2030-01-01")],
)
async def test_new_goal_starts_on_the_tehran_day(
    client: httpx.AsyncClient, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch, instant: str, day: str
) -> None:
    set_clock(monkeypatch, instant)
    goal = await new_goal(client, catalogue)
    stored = await client.get(f"/api/v1/goals/{goal}", headers=auth())
    assert stored.json()["start_date"] == day


async def test_target_must_be_future_when_chosen_but_not_revalidated_on_a_later_edit(
    client: httpx.AsyncClient, catalogue: Catalogue, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_clock(monkeypatch, "2029-12-31T20:29:59Z")
    goal = await new_goal(client, catalogue, start_date="2029-12-01", ready_by="2030-01-01")
    path = f"/api/v1/goals/{goal}"
    set_clock(monkeypatch, "2029-12-31T20:30:00Z")
    edited = await client.patch(path, json={"ready_by": "2030-01-01", "weekly_hours": 12}, headers=auth())
    assert edited.status_code == 200
    assert edited.json()["start_date"] == "2029-12-01"
    assert edited.json()["weekly_hours"] == 12
    later = await client.patch(path, json={"ready_by": "2030-01-02"}, headers=auth())
    assert later.status_code == 200
    invalid = await client.patch(path, json={"ready_by": "2030-01-01", "weekly_hours": 5}, headers=auth())
    assert invalid.status_code == 422
    assert invalid.json()["field"] == "ready_by"
    stored = (await client.get(path, headers=auth())).json()
    assert (stored["ready_by"], stored["weekly_hours"]) == ("2030-01-02", 12)
