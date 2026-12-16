"""Cards a person repeats, and months they chose to show."""

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from masir_api.database import ApiBase


class ReviewCard(ApiBase):
    """A question from the person's own notes. A card made by AI always quotes the line it comes from."""

    __tablename__ = "review_cards"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(String(80))
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("library_items.id", ondelete="CASCADE"), index=True)
    question: Mapped[str] = mapped_column(String(300))
    answer: Mapped[str] = mapped_column(String(600))
    quote: Mapped[str | None] = mapped_column(String(600))
    made_by: Mapped[str] = mapped_column(String(10))
    box: Mapped[int] = mapped_column(Integer, default=0)
    due_on: Mapped[date] = mapped_column(Date)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    __table_args__ = (
        CheckConstraint("made_by IN ('person', 'ai')", name="ck_review_card_made_by"),
        CheckConstraint("made_by = 'person' OR quote IS NOT NULL", name="ck_review_card_quote"),
        Index("ix_api_review_cards_due", "user_id", "due_on"),
    )


class SharedMonth(ApiBase):
    """A month as it was when the person shared it. Only the hash of the link's secret is kept."""

    __tablename__ = "shared_months"

    user_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    month: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    page: Mapped[dict[str, Any]] = mapped_column(JSONB)
    shared_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
