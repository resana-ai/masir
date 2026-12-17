"""
Pydantic v2 schemas for skills, skill taxonomy, and self-assessment.

Features:
- Skill response schemas with multilingual support
- "I can..." self-assessment statements (0-4 scale)
- Autocomplete and search schemas
- User skill management schemas
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class SkillBase(BaseModel):
    """Base skill schema."""

    name_fa: str = Field(..., min_length=1, max_length=200, description="Persian skill name")
    name_en: str = Field(..., min_length=1, max_length=200, description="English skill name")
    esco_id: str | None = Field(None, max_length=100, description="ESCO identifier")
    isco_code: str | None = Field(None, max_length=20, description="ISCO-08 code")
    category: str = Field("general", max_length=100, description="Skill category")
    level: Literal["basic", "intermediate", "advanced", "expert"] = Field(
        "intermediate", description="Taxonomy complexity level"
    )


class SkillCreate(SkillBase):
    """Schema for creating a new skill."""
    pass


class SkillResponse(SkillBase):
    """Schema for skill representation in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime


class SkillAutocompleteItem(BaseModel):
    """Item for skill search and autocomplete."""

    id: UUID
    name_fa: str
    name_en: str
    category: str
    level: str
    relevance_score: float = Field(1.0, ge=0.0, le=1.0)


class SkillAutocompleteResponse(BaseModel):
    """Response for skill autocomplete requests."""

    query: str
    results: list[SkillAutocompleteItem]
    total: int


# Self-Assessment "I can..." statements for 0-4 scale
class ICanStatement(BaseModel):
    """Behavioral "I can..." statement for skill level self-assessment."""

    level: int = Field(..., ge=0, le=4, description="Skill level (0-4)")
    statement_fa: str = Field(..., description="Persian behavioral statement")
    statement_en: str = Field(..., description="English behavioral statement")
    examples: list[str] = Field(default_factory=list, description="Concrete examples of this level")


class SkillAssessmentInfo(BaseModel):
    """Detailed assessment guidelines for a skill across all 0-4 levels."""

    skill_id: UUID
    skill_name_fa: str
    skill_name_en: str
    statements: list[ICanStatement]


class UserSkillAssessmentItem(BaseModel):
    """Individual skill assessment submission."""

    skill_id: UUID
    level: int = Field(..., ge=0, le=4, description="Self-assessed level (0=Unaware, 4=Expert)")
    evidence_url: HttpUrl | None = Field(None, description="Optional link to portfolio/evidence")


class UserSkillAssessmentRequest(BaseModel):
    """Request payload for submitting user skill assessments."""

    skills: list[UserSkillAssessmentItem] = Field(
        ...,
        min_length=1,
        description="List of skills with self-assessed levels"
    )


class UserSkillResponse(BaseModel):
    """Response schema for a user's assessed skill."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    skill_id: UUID
    skill_name_fa: str
    skill_name_en: str
    category: str
    level: int = Field(..., ge=0, le=4)
    level_description_fa: str
    level_description_en: str
    source: str
    evidence_url: str | None
    assessed_at: datetime


class UserSkillsListResponse(BaseModel):
    """Response containing all user skills."""

    user_skills: list[UserSkillResponse]
    total_skills: int


class ProfileSkillSuggestion(BaseModel):
    """A skill named on the person's Resana profile. The profile has no level, so the person rates it."""

    skill_id: UUID
    skill_name_fa: str
    skill_name_en: str


class ProfileImportResponse(BaseModel):
    suggestions: list[ProfileSkillSuggestion]
    unmatched: list[str] = Field(default_factory=list, description="Profile skills outside the taxonomy")
