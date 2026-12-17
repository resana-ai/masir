"""
Pydantic v2 schemas for learning resources, providers, and neutrality disclosures.
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ResourceProviderResponse(BaseModel):
    """Resource provider information."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    website_url: str
    affiliate_program: bool
    quality_score: float | None = None


class LearningResourceResponse(BaseModel):
    """Learning resource schema with Iranian accessibility and commercial disclosure tags."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    provider_id: UUID
    provider_name: str | None = None
    title: str
    url: str
    language: Literal["fa", "en", "mixed"]
    format: Literal["video", "text", "interactive", "book"]
    duration_hours: int | None = None
    duration_minutes: int | None = Field(None, description="The length its site gives, when it names the unit")
    teacher: str | None = None
    provider_name_en: str | None = None
    source: str | None = Field(None, description="The course source that read it; null for a row an editor wrote")
    source_rating: float | None = Field(None, description="Mean of the site's own learners, 1 to 5, on last_checked")
    source_ratings_count: int | None = None
    price_toman: int | None = None
    price_usd: float | None = None
    is_free: bool = Field(description="The page says it is free; false with no price means the price is unknown")
    level: Literal["beginner", "intermediate", "advanced"] | None = Field(None, description="Null: its page names no level")
    access_label: Literal["direct", "limited", "fx_payment", "unchecked"]
    is_affiliate: bool
    quality_score: float | None = Field(None, ge=1.0, le=5.0, description="Editorial score, null until reviewed")
    status: Literal["active", "broken", "blocked", "gone"]
    last_checked: datetime | None = Field(None, description="When its page was last read; price and rating are of that day")
    community_rating: float | None = Field(None, description="Average of people's ratings")
    ratings_count: int = 0
    broken_reports_count: int = 0
    skill_ids: list[UUID] = Field(default_factory=list)


class LearningResourceDetailResponse(LearningResourceResponse):
    """Detailed resource view including domestic or accessible alternative recommendations."""

    accessible_alternatives: list[LearningResourceResponse] = Field(default_factory=list)


class ResourceListResponse(BaseModel):
    """Paginated list of catalog resources."""

    resources: list[LearningResourceResponse]
    total: int
    page: int
    page_size: int


class ResourceReportBrokenRequest(BaseModel):
    """Broken or blocked link reporting payload."""

    reason: str | None = Field(
        None, max_length=500, description="Optional explanation of failure (404, blocked from Iran, paywall)"
    )


class ResourceSaveRequest(BaseModel):
    """User save/unsave toggle payload."""

    is_saved: bool


class ResourceRateRequest(BaseModel):
    """1 to 5 user rating submission."""

    rating: int = Field(ge=1, le=5, description="Rating from 1 (poor) to 5 (excellent)")


class ResourceActionResponse(BaseModel):
    """Status of user resource action."""

    resource_id: UUID
    is_saved: bool
    rating: int | None = None
    reported_broken: bool
    broken_reports_count: int
    status: str
