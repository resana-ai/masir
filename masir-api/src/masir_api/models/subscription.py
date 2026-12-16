"""Monthly use of the limited features. Plans and prices live in Core."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from masir_api.database import ApiBase


class UserQuotaUsage(ApiBase):
    """
    Tracks monthly quota consumption for rate-limited features.
    """

    __tablename__ = "user_quota_usages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    period_key: Mapped[str] = mapped_column(String(10), nullable=False, index=True)  # 'YYYY-MM'

    roadmap_reviews_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    role_suggestions_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sms_reminders_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ai_readme_feedback_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    __table_args__ = (UniqueConstraint("user_id", "period_key", name="uq_user_quota_period"),)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC)
    )
