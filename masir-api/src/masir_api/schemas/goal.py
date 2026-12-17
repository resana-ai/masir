"""
Pydantic v2 schemas for goals, goal creation, and skill gap analysis.

Features:
- Goal creation with validation constraints (2-40 hours, 50-90% readiness)
- Skill gap analysis schemas with deterministic prioritization
- Essential vs. bonus skill classification
- Transparent rationale explanations
"""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LearningChoices(BaseModel):
    """Which courses are offered for the steps of a goal. Empty: all."""

    model_config = ConfigDict(extra="ignore")

    language: Literal["fa", "en"] | None = Field(None, description="Courses in both languages fit either")
    max_price: int | None = Field(None, ge=0, le=10**9, description="Toman for one course; 0 is free only")
    formats: list[Literal["video", "text", "interactive", "book"]] = Field(default_factory=list, max_length=4)


class GoalCreateRequest(BaseModel):
    """Request payload for creating a new career goal."""

    reason: str | None = Field(None, max_length=300, description="Why it matters, in the person's words")
    ready_by: date | None = Field(None, description="The day the person would like to be ready")
    learning: LearningChoices = Field(default_factory=LearningChoices)

    role_id: UUID = Field(..., description="Target role identifier")
    weekly_hours: int = Field(
        10,
        ge=2,
        le=40,
        description="Weekly time commitment in hours (2-40 constraint)"
    )
    start_date: date = Field(
        default_factory=date.today,
        description="Target start date for learning plan"
    )
    target_readiness: float = Field(
        0.7,
        ge=0.5,
        le=0.9,
        description="Target market readiness percentage (50%-90%, never 100%)"
    )


class GoalUpdateRequest(BaseModel):
    """Request payload for updating an existing goal."""

    weekly_hours: int | None = Field(
        None, ge=2, le=40, description="Updated weekly time commitment"
    )
    target_readiness: float | None = Field(
        None, ge=0.5, le=0.9, description="Updated target readiness"
    )
    status: Literal["active", "paused", "achieved", "abandoned"] | None = Field(
        None, description="Updated goal lifecycle status"
    )
    reason: str | None = Field(None, max_length=300, description="null takes it away")
    ready_by: date | None = Field(None, description="null takes it away")
    learning: LearningChoices | None = Field(None, description="Replaces the earlier choices")


class GoalResponse(BaseModel):
    """Comprehensive goal response representation."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: str
    role_id: UUID
    role_slug: str
    role_title_fa: str
    role_title_en: str
    role_level: str
    status: Literal["active", "paused", "achieved", "abandoned"]
    weekly_hours: int = Field(..., ge=2, le=40)
    start_date: date
    target_readiness: float = Field(..., ge=0.5, le=0.9)
    current_readiness: float = Field(0.0, ge=0.0, le=1.0, description="Calculated coverage percentage")
    reason: str | None = None
    ready_by: date | None = None
    learning: LearningChoices = Field(default_factory=LearningChoices)
    created_at: datetime
    updated_at: datetime


class GoalListResponse(BaseModel):
    """List response for user goals."""

    goals: list[GoalResponse]
    active_count: int
    quota_limit: int | None = Field(..., description="Active goals the plan allows; null means unlimited")
    can_create_more: bool


# Skill Gap Analysis Schemas
class SkillGapItem(BaseModel):
    """Individual skill gap item with deterministic prioritization."""

    skill_id: UUID
    skill_name_fa: str
    skill_name_en: str
    importance: Literal["essential", "bonus"]
    required_level: int = Field(..., ge=1, le=4)
    current_level: int = Field(..., ge=0, le=4)
    gap_size: int = Field(..., ge=1, le=4, description="required_level - current_level")
    market_demand: float | None = Field(
        None, ge=0.0, le=1.0, description="Share of real postings asking for it; null until 30 were read"
    )
    prerequisite_boost: float = Field(1.0, ge=1.0, description="Multiplier if this unblocks other skills")
    priority_score: float = Field(..., description="demand × gap_size × prerequisite_boost")
    rationale_fa: str = Field(..., description="Transparent explanation of priority rank")
    rationale_en: str = Field(..., description="English explanation of priority rank")
    estimated_hours: int = Field(..., ge=1, description="Estimated study/practice hours to close gap")


class SkillGapSummary(BaseModel):
    """High-level summary of skills analysis for a goal."""

    total_required_skills: int
    covered_skills_count: int
    gap_skills_count: int
    readiness_percentage: float = Field(..., ge=0.0, le=100.0, description="Mathematical coverage %")
    essential_gaps_count: int
    bonus_gaps_count: int
    total_estimated_hours: int


class SkillGapResponse(BaseModel):
    """Complete skill gap analysis for a career goal."""

    goal_id: UUID
    role_id: UUID
    role_title_fa: str
    role_title_en: str
    summary: SkillGapSummary
    essential_gaps: list[SkillGapItem] = Field(
        default_factory=list,
        description="Gaps in essential skills, sorted by priority"
    )
    bonus_gaps: list[SkillGapItem] = Field(
        default_factory=list,
        description="Gaps in bonus skills, sorted by priority"
    )
    computed_at: datetime
