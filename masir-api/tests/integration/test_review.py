"""Project steps, review cards from a person's notes, and the review of a month with its shared page."""

import json
from datetime import UTC, datetime, timedelta

import httpx
import jdatetime
import pytest
from sqlalchemy import update

from masir_api.database import session_scope
from masir_api.models import ReviewCard
from masir_api.services.card_service import today, usable
from tests.support import Catalogue, FakeCore, auth, new_goal, new_roadmap, rate

NOTES = "PEP 8 asks for four spaces.\nA generator gives one value at a time with yield.\nلیست تغییرپذیر است، تاپل نه."


async def book(client: httpx.AsyncClient, notes: str | None = NOTES) -> str:
    made = await client.post("/api/v1/me/library", json={"title": "Fluent Python", "notes": notes}, headers=auth())
    assert made.status_code == 201, made.text
    return str(made.json()["id"])


async def test_a_card_waits_longer_each_time_it_is_known(client: httpx.AsyncClient) -> None:
    item = await book(client)
    card = {"question": "What does yield do?", "answer": "Gives one value at a time"}
    made = (await client.post(f"/api/v1/me/library/{item}/cards", json=card, headers=auth())).json()
    assert (made["made_by"], made["box"], made["quote"]) == ("person", 0, None)
    url = f"/api/v1/me/cards/{made['id']}/answer"
    waits = []
    for known in (True, True, True, False, True):
        async with session_scope() as session:
            await session.execute(update(ReviewCard).values(due_on=today()))
            await session.commit()
        due = (await client.get("/api/v1/me/cards", headers=auth())).json()
        assert [one["id"] for one in due["due"]] == [made["id"]]
        after = (await client.post(url, json={"known": known}, headers=auth())).json()
        waits.append((datetime.fromisoformat(after["due_on"]).date() - today()).days)
        again = (
            await client.post(url, json={"known": True}, headers=auth())
        ).json()  # not due: a second click is nothing
        assert again["due_on"] == after["due_on"]
    assert waits == [1, 3, 7, 1, 1]
    nothing = (await client.get("/api/v1/me/cards", headers=auth())).json()
    assert (nothing["due"], nothing["total"], nothing["next_on"]) == ([], 1, (today() + timedelta(days=1)).isoformat())
    assert (await client.post(url, json={"known": True}, headers=auth("omid"))).status_code == 404
    assert (await client.delete(f"/api/v1/me/cards/{made['id']}", headers=auth())).status_code == 204


async def test_ai_drafts_are_kept_only_with_a_true_quote_and_nothing_is_stored(
    client: httpx.AsyncClient, core: FakeCore
) -> None:
    item = await book(client)
    true = {"question": "چه چیزی تغییرپذیر است؟", "answer": "لیست", "quote": "لیست تغییرپذیر است، تاپل نه."}
    false = {"question": "Who made Python?", "answer": "Guido", "quote": "Python was made by Guido."}
    core.chat = json.dumps({"cards": [true, false, {"question": "x"}]})
    drafts = (await client.post(f"/api/v1/me/library/{item}/cards/draft", headers=auth())).json()
    assert drafts == [true]
    assert (await client.get(f"/api/v1/me/library/{item}/cards", headers=auth())).json() == []
    kept = await client.post(f"/api/v1/me/library/{item}/cards", json=true | {"made_by": "ai"}, headers=auth())
    assert (kept.status_code, kept.json()["made_by"]) == (201, "ai")
    for bad in (false | {"made_by": "ai"}, {"question": "a b c", "answer": "x", "made_by": "ai"}):
        assert (await client.post(f"/api/v1/me/library/{item}/cards", json=bad, headers=auth())).status_code == 422


async def test_without_a_model_or_notes_the_person_is_told(client: httpx.AsyncClient, core: FakeCore) -> None:
    core.status["/ai/chat/completions"] = 403
    failed = await client.post(f"/api/v1/me/library/{await book(client)}/cards/draft", headers=auth())
    assert (failed.status_code, failed.json()["type"].rpartition("/")[2]) == (503, "ai-unavailable")
    short = await client.post(f"/api/v1/me/library/{await book(client, 'yield')}/cards/draft", headers=auth())
    assert short.status_code == 409


@pytest.mark.parametrize("answer", ["", "no json", "{}", '{"cards": 3}', '{"cards": ["x", {"question": 1}]}'])
def test_an_unusable_answer_gives_no_cards(answer: str) -> None:
    assert usable(answer, NOTES) == []


async def test_a_project_keeps_its_steps_check_and_link(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    roadmap = await new_roadmap(client, await new_goal(client, catalogue))
    milestone = roadmap["milestones"][0]
    project = milestone["practice_projects"][0]
    assert (project["status"], project["self_check"], project["result_url"]) == ("not_started", {}, None)
    url = f"/api/v1/practice-projects/{project['id']}"
    step = project["deliverables"][0]["id"]
    work = {"done": [step], "self_check": {"works": 2, "explained": 1}, "result_url": "https://git.example/sara/shop"}
    saved = (await client.put(url, json=work, headers=auth())).json()
    assert [one["id"] for one in saved["deliverables"] if one["completed"]] == [step]
    assert (saved["status"], saved["self_check"], saved["result_url"]) == (
        "in_progress",
        work["self_check"],
        work["result_url"],
    )
    assert (await client.put(url, json=work | {"done": ["other"]}, headers=auth())).status_code == 422
    assert (await client.put(url, json=work | {"self_check": {"works": 3}}, headers=auth())).status_code == 422
    assert (await client.put(url, json=work, headers=auth("omid"))).status_code == 404
    await client.post(
        f"/api/v1/roadmaps/{roadmap['id']}/milestones/{milestone['id']}/complete", json={}, headers=auth()
    )
    assert (await client.put(url, json=work, headers=auth())).status_code == 409


async def test_a_month_is_counted_and_shared_only_as_chosen(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    now = jdatetime.date.fromgregorian(date=today())
    url = f"/api/v1/me/months/{now.year}/{now.month}"
    assert (await client.post(f"{url}/share", json={"parts": ["tasks"]}, headers=auth())).status_code == 409  # empty
    await rate(client, {catalogue.skills["SQL"]: 1})
    roadmap = await new_roadmap(client, await new_goal(client, catalogue))
    first = roadmap["milestones"][0]
    done = await client.post(
        f"/api/v1/roadmaps/{roadmap['id']}/milestones/{first['id']}/complete",
        json={"project_url": "https://git.example/sara/report"},
        headers=auth(),
    )
    assert done.status_code == 200, done.text
    item = await book(client)
    await client.patch(f"/api/v1/me/library/{item}", json={"progress": 100}, headers=auth())
    body = (await client.get(url, headers=auth())).json()
    assert body["shared_at"] is None
    assert [(m["title"], m["project_url"]) for m in body["facts"]["milestones"]] == [
        (first["title"], "https://git.example/sara/report")
    ]
    assert [one["title"] for one in body["facts"]["finished"]] == ["Fluent Python"]
    assert body["facts"]["readiness"][0]["last"] >= body["facts"]["readiness"][0]["first"]
    link = await client.post(f"{url}/share", json={"parts": ["finished"], "note": "ماه خوبی بود"}, headers=auth())
    page = await client.get(f"/api/v1/shared-months/{link.json()['token']}")
    shown = page.json()
    assert (shown["tasks"], shown["milestones"], shown["readiness"], shown["name"]) == (None, None, None, None)
    assert (len(shown["finished"]), shown["note"]) == (1, "ماه خوبی بود")
    assert "sara" not in page.text
    assert page.headers["x-robots-tag"] == "noindex"
    exported = (await client.get("/api/v1/me/export", headers=auth())).text
    assert "token_hash" not in exported
    assert (await client.delete(f"{url}/share", headers=auth())).status_code == 204
    assert (await client.get(f"/api/v1/shared-months/{link.json()['token']}")).status_code == 404


async def test_only_months_that_have_begun(client: httpx.AsyncClient) -> None:
    later = jdatetime.date.fromgregorian(date=(datetime.now(UTC) + timedelta(days=40)).date())
    for path in (f"{later.year}/{later.month}", "1405/13", "1200/1"):
        assert (await client.get(f"/api/v1/me/months/{path}", headers=auth())).status_code == 404
    assert (await client.get("/api/v1/me/months/1404/12", headers=auth())).json()["facts"]["tasks_planned"] == 0
