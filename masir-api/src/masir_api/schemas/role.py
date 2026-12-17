"""
Pydantic v2 schemas for Roles, Market Demand, and Role Suggestions.
"""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Pagination(BaseModel):
    """Pagination metadata for list endpoints."""

    total: int = Field(..., ge=0, description="Total number of items")
    limit: int = Field(20, ge=1, le=100, description="Page item limit")
    offset: int = Field(0, ge=0, description="Pagination offset")
    has_next: bool = Field(False, description="Whether more pages exist")


class RoleResponse(BaseModel):
    """Summary representation of a career role."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    slug: str
    title_fa: str
    title_en: str
    description_fa: str
    description_en: str
    level: Literal["intern", "junior", "mid", "senior"]
    category: str
    esco_id: str | None = None
    isco_code: str | None = None
    created_at: datetime


class RoleSkillRequirementSchema(BaseModel):
    """Required skill for a role."""

    model_config = ConfigDict(from_attributes=True)

    skill_id: UUID
    skill_name_fa: str
    skill_name_en: str
    importance: Literal["essential", "bonus"]
    min_level: int = Field(1, ge=1, le=4)
    market_demand: float | None = Field(None, ge=0.0, le=1.0)


class ObservationWindow(BaseModel):
    """Date window for market demand observations."""

    start_date: date
    end_date: date


class SkillDemandItem(BaseModel):
    """Demand percentage and statistics for an individual skill."""

    model_config = ConfigDict(from_attributes=True)

    skill_id: UUID | None = None  # null when the postings name a skill outside the taxonomy
    skill_name_fa: str
    skill_name_en: str
    demand_percentage: float = Field(..., ge=0.0, le=100.0)
    sample_size: int = Field(..., ge=0)
    observation_window: ObservationWindow
    data_source: Literal["resana", "jaryan_mirror"] = "resana"
    essential: bool = True


class MarketSummary(BaseModel):
    """High-level summary of market statistics for a role."""

    total_postings: int = Field(..., ge=0)
    cities: list[str] = Field(default_factory=list)
    remote_percentage: float = Field(0.0, ge=0.0, le=100.0)
    insufficient_data: bool = Field(
        ...,
        description="True if sample size is under 30 postings (<30 statistical threshold)",
    )
    window: ObservationWindow


class MarketDemandResponse(BaseModel):
    """Statistical market demand response for a role."""

    role_id: UUID
    slug: str
    title_fa: str
    title_en: str
    level: str
    sample_size: int = Field(..., ge=0)
    insufficient_data: bool = Field(
        ...,
        description="True if sample size is under 30 postings (<30 statistical threshold)",
    )
    observation_window: ObservationWindow
    data_source: Literal["resana", "jaryan_mirror"] = "resana"
    skill_demands: list[SkillDemandItem] = Field(default_factory=list)
    market_summary: MarketSummary
    computed_at: datetime


class RoleDetailResponse(RoleResponse):
    """Comprehensive role details including requirements and market summary."""

    skill_requirements: list[RoleSkillRequirementSchema] = Field(default_factory=list)
    market_summary: MarketSummary | None = None


class RoleListResponse(BaseModel):
    """List response for role search and discovery."""

    roles: list[RoleResponse]
    pagination: Pagination


class LabourQuarter(BaseModel):
    """A quarter of the Gregorian year; people of 15 years and older."""

    year: int
    quarter: int = Field(ge=1, le=4)
    unemployment: float = Field(description="Percent of the labour force")
    participation: float = Field(description="Percent of the population")


class LabourMarket(BaseModel):
    """ILOSTAT's figures from the Labour Force Survey of the Statistical Centre of Iran."""

    quarters: list[LabourQuarter] = Field(description="Newest first; empty until they were read")
    read_at: datetime | None
    source_url: str
