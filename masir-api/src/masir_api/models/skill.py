"""
SQLAlchemy models for skills and skill taxonomy.

Models:
- Skill: Core skill definitions with ESCO/ISCO mappings
- UserSkill: User's self-assessed skill levels with evidence
"""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from masir_api.database import ApiBase

if TYPE_CHECKING:
    from masir_api.models.role import RoleSkillRequirement


class Skill(ApiBase):
    """
    Core skill taxonomy with multilingual names and classification mappings.

    Constraints:
    - Names must be unique within language
    - ESCO/ISCO IDs are optional but indexed for taxonomy integration
    """

    __tablename__ = "skills"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name_fa: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(200), index=True, nullable=False)

    # European Skills, Competences and Occupations (ESCO) integration
    esco_id: Mapped[str | None] = mapped_column(String(100), index=True, nullable=True)

    # International Standard Classification of Occupations (ISCO-08) integration
    isco_code: Mapped[str | None] = mapped_column(String(20), index=True, nullable=True)

    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False, default="general")

    # Skill complexity level for taxonomy organization
    level: Mapped[str] = mapped_column(
        String(20),
        index=True,
        nullable=False,
        default="intermediate"
    )  # basic, intermediate, advanced, expert

    # Skills to learn first, as strings of their ids (editorial data)
    prerequisite_skill_ids: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False
    )

    # Relationships
    role_requirements: Mapped[list["RoleSkillRequirement"]] = relationship(
        "RoleSkillRequirement",
        back_populates="skill",
        cascade="all, delete-orphan",
        lazy="select"
    )

    __table_args__ = (
        UniqueConstraint('name_fa', name='uq_skill_name_fa'),
        UniqueConstraint('name_en', name='uq_skill_name_en'),
        UniqueConstraint('esco_id', name='uq_skill_esco_id'),
    )


class UserSkill(ApiBase):
    """
    User's self-assessed skill proficiency with evidence tracking.

    Constraints:
    - Level: 0-4 scale (0=Unaware, 1=Novice, 2=Intermediate, 3=Advanced, 4=Expert)
    - Unique per user-skill combination
    - Evidence URLs are optional but recommended for verification
    """

    __tablename__ = "user_skills"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    skill_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("skills.id"), nullable=False)

    # Self-assessed proficiency level (0-4)
    level: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # How this skill assessment was created
    source: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="manual"
    )  # manual, profile, project, tavan

    # Optional evidence URL for skill demonstration
    evidence_url: Mapped[str | None] = mapped_column(Text, nullable=True)

    # When this skill was last assessed
    assessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False
    )

    # Relationships
    skill: Mapped["Skill"] = relationship("Skill", lazy="selectin")

    __table_args__ = (
        UniqueConstraint('user_id', 'skill_id', name='uq_user_skill'),
    )

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        # Validate level constraint
        if hasattr(self, 'level') and not (0 <= self.level <= 4):
            raise ValueError(f"Skill level must be between 0 and 4, got {self.level}")

    @property
    def level_description_fa(self) -> str:
        """Persian description of skill level."""
        descriptions = {
            0: "بلد نیستم",
            1: "آشنا",
            2: "مستقل",
            3: "مسلط",
            4: "حرفه‌ای"
        }
        return descriptions.get(self.level, "نامشخص")

    @property
    def level_description_en(self) -> str:
        """English description of skill level."""
        descriptions = {
            0: "Unaware",
            1: "Novice",
            2: "Intermediate",
            3: "Advanced",
            4: "Expert"
        }
        return descriptions.get(self.level, "Unknown")
