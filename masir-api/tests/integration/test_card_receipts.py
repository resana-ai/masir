"""A reviewed card has to belong to exactly these notes when it is saved."""

import asyncio
from datetime import date
from uuid import UUID

import httpx
import pytest
from sqlalchemy import select

from masir_api.database import session_scope
from masir_api.errors import Problem
from masir_api.models import ReviewCard
from masir_api.schemas.review import CardCreate, CardResponse
from masir_api.services import card_service, library_service
from tests.support import auth

LINE = "A Python generator produces one value at a time."
DRAFT = {
    "question": "What does a Python generator produce?",
    "answer": "One value at a time",
    "quote": LINE,
    "made_by": "ai",
}


async def item(client: httpx.AsyncClient, notes: str | None = LINE) -> str:
    created = await client.post("/api/v1/me/library", json={"title": "Study notebook", "notes": notes}, headers=auth())
    assert created.status_code == 201
    return str(created.json()["id"])


async def test_two_keeps_and_a_late_repeat_preserve_the_same_card_and_progress(client: httpx.AsyncClient) -> None:
    path = f"/api/v1/me/library/{await item(client)}/cards"
    first, second = await asyncio.gather(*(client.post(path, json=DRAFT, headers=auth()) for _ in range(2)))
    assert first.status_code == second.status_code == 201
    assert first.json() == second.json()
    card = first.json()["id"]
    reviewed = await client.post(f"/api/v1/me/cards/{card}/answer", json={"known": True}, headers=auth())
    assert reviewed.json()["box"] == 1
    assert (await client.post(path, json=DRAFT, headers=auth())).json() == reviewed.json()
    assert (await client.get(path, headers=auth())).json() == [reviewed.json()]
    assert (await client.post(path, json=DRAFT, headers=auth("omid"))).status_code == 404
    another = await client.post(path, json=DRAFT | {"question": "What does it return per step?"}, headers=auth())
    assert another.status_code == 201 and another.json()["id"] != card
    assert len((await client.get(path, headers=auth())).json()) == 2


@pytest.mark.parametrize("first_known", [True, False])
async def test_a_stale_answer_cannot_change_the_first_review(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, first_known: bool
) -> None:
    monkeypatch.setattr(card_service, "today", lambda: date(2027, 1, 8))
    path = f"/api/v1/me/library/{await item(client)}/cards"
    created = await client.post(path, json=DRAFT, headers=auth())
    assert created.status_code == 201
    key = UUID(created.json()["id"])
    async with session_scope() as session:
        # Both requests have read the due card before the first decision commits.
        stale = await card_service.owned_card(session, "sara", key)
        first = await client.post(f"/api/v1/me/cards/{key}/answer", json={"known": first_known}, headers=auth())
        assert first.status_code == 200
        expected = first.json()
        assert expected["box"] == int(first_known)
        assert expected["due_on"] == "2027-01-09"
        assert expected["reviewed_at"] is not None
        assert stale.reviewed_at is None
        late = await card_service.answer(session, stale, known=not first_known)
        await session.commit()
        assert CardResponse.model_validate(late).model_dump(mode="json") == expected
    assert (await client.get(path, headers=auth())).json() == [expected]


async def test_answer_after_a_card_was_removed_reports_the_missing_card(client: httpx.AsyncClient) -> None:
    path = f"/api/v1/me/library/{await item(client)}/cards"
    created = await client.post(path, json=DRAFT, headers=auth())
    assert created.status_code == 201
    key = UUID(created.json()["id"])
    async with session_scope() as session:
        stale = await card_service.owned_card(session, "sara", key)
        assert (await client.delete(f"/api/v1/me/cards/{key}", headers=auth())).status_code == 204
        with pytest.raises(Problem) as missing:
            await card_service.answer(session, stale, known=True)
        assert missing.value.status == 404
    assert (await client.get(path, headers=auth())).json() == []


@pytest.mark.parametrize("remove", [False, True])
async def test_keep_rereads_the_owned_item_after_a_change_in_another_tab(
    client: httpx.AsyncClient, remove: bool
) -> None:
    key = await item(client)
    path = f"/api/v1/me/library/{key}"
    async with session_scope() as session:
        before = await library_service.owned_item(session, "sara", UUID(key))
        if remove:
            assert (await client.delete(path, headers=auth())).status_code == 204
        else:
            assert (await client.patch(path, json={"notes": "Rewritten."}, headers=auth())).status_code == 200
        with pytest.raises(Problem) as denied:
            await card_service.add_card(session, before, CardCreate.model_validate(DRAFT))
        assert denied.value.status == (404 if remove else 422)
        assert not await session.scalar(select(ReviewCard).where(ReviewCard.item_id == UUID(key)))


async def test_bad_notes_are_stopped_before_inference(client: httpx.AsyncClient) -> None:
    key = await item(client, None)
    path = f"/api/v1/me/library/{key}"
    assert (await client.post(path + "/cards/draft", headers=auth())).status_code == 409
    assert (await client.patch(path, headers=auth(), json={"notes": "x" * 20_001})).status_code == 422
    assert (await client.get(path + "/cards", headers=auth())).json() == []
    assert (await client.post(path + "/cards", headers=auth(), json=DRAFT)).status_code == 422
