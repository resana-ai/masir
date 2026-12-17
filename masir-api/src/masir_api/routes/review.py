"""Review cards and the review of a month. Private; only a page the person shared can be opened by its link."""

from uuid import UUID

from fastapi import APIRouter, Response

from masir_api.database import release
from masir_api.routes.deps import GoalsReaderHuman, GoalsWriterHuman, Session
from masir_api.schemas.review import (
    CardAnswer,
    CardCreate,
    CardDraft,
    CardResponse,
    DueCards,
    MonthReview,
    MonthShare,
    SharedMonthLink,
    SharedMonthPage,
)
from masir_api.services import card_service, library_service, month_service
from masir_api.services.rate_limit import SLOW, allow

router = APIRouter(prefix="/api/v1", tags=["review"])


@router.get("/me/cards")
async def list_due_cards(who: GoalsReaderHuman, session: Session) -> DueCards:
    return await card_service.due_cards(session, who.sub)


@router.get("/me/library/{item_id}/cards")
async def list_item_cards(item_id: UUID, who: GoalsReaderHuman, session: Session) -> list[CardResponse]:
    item = await library_service.owned_item(session, who.sub, item_id)
    return [CardResponse.model_validate(card) for card in await card_service.cards_of(session, item)]


@router.post("/me/library/{item_id}/cards", status_code=201)
async def add_card(item_id: UUID, request: CardCreate, who: GoalsWriterHuman, session: Session) -> CardResponse:
    item = await library_service.owned_item(session, who.sub, item_id)
    card = await card_service.add_card(session, item, request)
    await session.commit()
    return CardResponse.model_validate(card)


@router.post("/me/library/{item_id}/cards/draft")
async def draft_cards(item_id: UUID, who: GoalsWriterHuman, session: Session) -> list[CardDraft]:
    """Sends the notes of this item to the model of Resana Core. Nothing is stored; a line that is not quoted word for
    word is thrown away."""
    item = await library_service.owned_item(session, who.sub, item_id)
    await release(session)
    await allow("model", who.sub, SLOW)
    return await card_service.draft_cards(item, who.org_id)


@router.post("/me/cards/{card_id}/answer")
async def answer_card(card_id: UUID, request: CardAnswer, who: GoalsWriterHuman, session: Session) -> CardResponse:
    card = await card_service.owned_card(session, who.sub, card_id)
    await card_service.answer(session, card, known=request.known)
    await session.commit()
    return CardResponse.model_validate(card)


@router.delete("/me/cards/{card_id}", status_code=204)
async def remove_card(card_id: UUID, who: GoalsWriterHuman, session: Session) -> Response:
    await session.delete(await card_service.owned_card(session, who.sub, card_id))
    await session.commit()
    return Response(status_code=204)


@router.get("/me/months/{year}/{month}")
async def get_month(year: int, month: int, who: GoalsReaderHuman, session: Session) -> MonthReview:
    """A Jalali month, counted from what the person recorded."""
    return await month_service.review(session, who.sub, year, month)


@router.post("/me/months/{year}/{month}/share", status_code=201)
async def share_month(
    year: int, month: int, request: MonthShare, who: GoalsWriterHuman, session: Session
) -> SharedMonthLink:
    token = await month_service.share(session, who.sub, year, month, request)
    await session.commit()
    return SharedMonthLink(token=token)


@router.delete("/me/months/{year}/{month}/share", status_code=204)
async def stop_sharing_month(year: int, month: int, who: GoalsWriterHuman, session: Session) -> Response:
    await month_service.stop_sharing(session, who.sub, year, month)
    await session.commit()
    return Response(status_code=204)


@router.get("/shared-months/{token}")
async def get_shared_month(token: str, session: Session, response: Response) -> SharedMonthPage:
    """For anybody with the link, until the person takes it back."""
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex"
    return await month_service.shared_page(session, token)
