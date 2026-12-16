"""Books, courses and articles a person brought themselves. Nobody else sees them."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from masir_api.database import ApiBase


class LibraryItem(ApiBase):
    __tablename__ = "library_items"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(String(80), index=True)
    title: Mapped[str] = mapped_column(String(255))
    author: Mapped[str | None] = mapped_column(String(200))
    url: Mapped[str | None] = mapped_column(String(1000))
    format: Mapped[str] = mapped_column(String(20), default="book")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[str | None] = mapped_column(Text)
    # a course of the catalogue the person is following
    resource_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("learning_resources.id", ondelete="SET NULL"), index=True
    )
    certificate_url: Mapped[str | None] = mapped_column(String(1000))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC)
    )

    __table_args__ = (
        UniqueConstraint("user_id", "resource_id", name="uq_library_item_resource"),
        CheckConstraint("progress BETWEEN 0 AND 100", name="ck_library_item_progress"),
        CheckConstraint("format IN ('video', 'text', 'interactive', 'book')", name="ck_library_item_format"),
    )


class CourseSearch(ApiBase):
    """A search of the course page the person gave a name."""

    __tablename__ = "course_searches"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(String(80), index=True)
    name: Mapped[str] = mapped_column(String(80))
    query: Mapped[str] = mapped_column(String(600))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_course_search_name"),)
