"""
Pydantic v2 schemas for Job Market Readiness assessment and Next Steps.

Complies with Constitution Principle I:
- Readiness metric strictly denotes mathematical coverage percentage (0-100%)
- Explicitly disclaims hiring probability, employment certainty, or interview success
- Statistical sample size disclosure (flags insufficient data when postings < 30)
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MissingSkillItem(BaseModel):
    """A required skill that the user has not yet fully covered."""

    model_config = ConfigDict(from_attributes=True)

    skill_id: UUID = Field(..., description="Unique skill ID")
    skill_name_fa: str = Field(..., description="Persian skill title")
    skill_name_en: str = Field(..., description="English skill title")
    importance: Literal["essential", "bonus"] = Field(..., description="Skill importance tier")
    required_level: int = Field(..., ge=1, le=4, description="Minimum required proficiency level (1-4)")
    current_level: int = Field(..., ge=0, le=4, description="User's current proficiency level (0-4)")
    gap_size: int = Field(..., ge=1, le=4, description="Skill gap (required - current)")
    market_demand: float | None = Field(
        None, ge=0.0, le=1.0, description="Share of real postings asking for it; null until 30 were read"
    )


class CoveredSkillItem(BaseModel):
    """A required skill that the user has successfully covered."""

    model_config = ConfigDict(from_attributes=True)

    skill_id: UUID = Field(..., description="Unique skill ID")
    skill_name_fa: str = Field(..., description="Persian skill title")
    skill_name_en: str = Field(..., description="English skill title")
    importance: Literal["essential", "bonus"] = Field(..., description="Skill importance tier")
    required_level: int = Field(..., ge=1, le=4, description="Minimum required proficiency level (1-4)")
    current_level: int = Field(..., ge=1, le=4, description="User's current proficiency level (1-4)")


class HistoricalReadinessPoint(BaseModel):
    """Historical readiness snapshot point for progress tracking."""

    model_config = ConfigDict(from_attributes=True)

    recorded_at: datetime = Field(..., description="Timestamp of the snapshot")
    readiness_percentage: float = Field(..., ge=0.0, le=100.0, description="Mathematical readiness percentage")
    milestones_completed: int = Field(..., ge=0, description="Number of milestones completed at this point")


class NextStepRecommendation(BaseModel):
    """Actionable next step recommendation based on current readiness."""

    model_config = ConfigDict(from_attributes=True)

    title_fa: str = Field(..., description="Persian action title")
    title_en: str = Field(..., description="English action title")
    description_fa: str = Field(..., description="Persian explanation")
    description_en: str = Field(..., description="English explanation")
    action_type: Literal["job_search", "milestone_continue", "cv_review", "assessment_update"] = Field(
        ..., description="Type of recommended action"
    )
    url: str | None = Field(None, description="Actionable URL (e.g. pre-filtered Resana job search)")
    filter_skills: list[str] = Field(default_factory=list, description="Skills used to pre-filter jobs")


class ReadinessReportResponse(BaseModel):
    """
    Complete Job Market Readiness assessment response.

    In accordance with Constitution Principle I:
    - readiness_percentage: Strictly mathematical coverage of market requirements
    - Never expresses employment probability or hiring guarantees
    - Always includes statistical sample size and explicit disclaimers
    """

    model_config = ConfigDict(from_attributes=True)

    goal_id: UUID = Field(..., description="Target goal ID")
    role_id: UUID = Field(..., description="Target role ID")
    role_title_fa: str = Field(..., description="Target role Persian title")
    role_title_en: str = Field(..., description="Target role English title")
    role_slug: str = Field(..., description="Target role slug")

    # Mathematical coverage metrics
    readiness_percentage: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="Percentage of market requirements covered, NOT employment probability",
    )
    target_readiness: float = Field(
        ...,
        ge=0.5,
        le=0.9,
        description="Goal target readiness threshold (50%-90%)",
    )
    threshold_reached: bool = Field(
        ...,
        description="Whether current mathematical readiness meets or exceeds target threshold",
    )
    covered_skills_count: int = Field(..., ge=0, description="Count of skills meeting requirement level")
    total_essential_skills: int = Field(..., ge=0, description="Total essential skills required for role")
    total_required_skills: int = Field(..., ge=0, description="Total skills (essential + bonus) required")

    # Statistical validity per Constitution Principle I
    sample_size: int = Field(
        ...,
        ge=0,
        description="Underlying market postings sample size used for requirements analysis",
    )
    is_data_sufficient: bool = Field(
        ...,
        description="False if sample size < 30 postings, mandating insufficient data disclosure",
    )

    # Mandatory Honest Guidance Disclaimers
    disclaimer_fa: str = Field(
        default="درصد آمادگی فقط نشان می‌دهد مهارت‌های شما چقدر از نیازهای این شغل را پوشش می‌دهد. این عدد احتمال استخدام یا قبولی در مصاحبه نیست و کاری را تضمین نمی‌کند.",
        description="Mandatory Persian disclaimer regarding non-probabilistic nature of readiness metric",
    )
    disclaimer_en: str = Field(
        default="Readiness percentage is strictly the mathematical coverage of job posting requirements and does not represent employment probability, hiring likelihood, or job guarantee.",
        description="Mandatory English disclaimer regarding non-probabilistic nature of readiness metric",
    )

    # Detailed skills breakdown
    covered_skills: list[CoveredSkillItem] = Field(
        default_factory=list, description="Skills where user meets or exceeds required level"
    )
    missing_skills: list[MissingSkillItem] = Field(
        default_factory=list, description="Remaining skill gaps to reach full coverage"
    )

    # Historical trend & next steps
    historical_trend: list[HistoricalReadinessPoint] = Field(
        default_factory=list, description="Historical progress points over time"
    )
    next_steps: list[NextStepRecommendation] = Field(
        default_factory=list, description="Actionable next step recommendations"
    )

    evaluated_at: datetime = Field(..., description="Timestamp of this readiness evaluation")
