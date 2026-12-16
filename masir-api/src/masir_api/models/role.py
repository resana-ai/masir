"""
Role, RoleSkillRequirement, and MarketDemandSnapshot SQLAlchemy models.
"""

import uuid
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from masir_api.database import ApiBase

if TYPE_CHECKING:
    from masir_api.models.skill import Skill


class Role(ApiBase):
    """Normalized career role definition."""

    __tablename__ = "roles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    slug: Mapped[str] = mapped_column(
        String(100), unique=True, index=True, nullable=False
    )
    title_fa: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    title_en: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    description_fa: Mapped[str] = mapped_column(Text, default="", nullable=False)
    description_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    level: Mapped[str] = mapped_column(
        String(20), index=True, nullable=False, default="junior"
    )  # intern, junior, mid, senior
    category: Mapped[str] = mapped_column(
        String(100), index=True, nullable=False, default="tech"
    )
    esco_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    isco_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationships
    skill_requirements: Mapped[list["RoleSkillRequirement"]] = relationship(
        "RoleSkillRequirement",
        back_populates="role",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    market_snapshots: Mapped[list["MarketDemandSnapshot"]] = relationship(
        "MarketDemandSnapshot",
        back_populates="role",
        cascade="all, delete-orphan",
        lazy="select",
    )


class RoleSkillRequirement(ApiBase):
    """Skill requirement mapped to a role."""

    __tablename__ = "role_skill_requirements"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
        default=uuid.uuid4,
    )
    skill_name_fa: Mapped[str] = mapped_column(String(150), nullable=False)
    skill_name_en: Mapped[str] = mapped_column(String(150), nullable=False)
    importance: Mapped[str] = mapped_column(
        String(20), nullable=False, default="essential"
    )  # essential, bonus
    min_level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)  # 1 to 4
    market_demand: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )  # 0.0 - 1.0 from postings, or unknown until enough postings were read

    role: Mapped["Role"] = relationship("Role", back_populates="skill_requirements")
    skill: Mapped["Skill"] = relationship("Skill", back_populates="role_requirements")


class MarketDemandSnapshot(ApiBase):
    """Empirical market demand observation for a role and skill."""

    __tablename__ = "market_demand_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), index=True, nullable=True
    )
    skill_name_fa: Mapped[str | None] = mapped_column(String(150), nullable=True, default="")
    skill_name_en: Mapped[str | None] = mapped_column(String(150), nullable=True, default="")
    demand_percentage: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )  # 0.0 to 100.0
    sample_size: Mapped[int] = mapped_column(Integer, nullable=False)
    observation_start: Mapped[date] = mapped_column(Date, nullable=False)
    observation_end: Mapped[date] = mapped_column(Date, nullable=False)
    data_source: Mapped[str] = mapped_column(
        String(50), default="resana", nullable=False
    )  # resana, jaryan_mirror
    city_filter: Mapped[str | None] = mapped_column(String(100), nullable=True)
    remote_filter: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    skill_breakdown: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    cities: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    remote_percentage: Mapped[float | None] = mapped_column(Float, nullable=True)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    role: Mapped["Role"] = relationship("Role", back_populates="market_snapshots")

    __table_args__ = (
        Index("ix_market_demand_role_created", "role_id", "created_at"),
        Index("ix_market_demand_skill_created", "skill_id", "created_at"),
    )
