"""
Pydantic v2 schemas for weekly plans, tasks, reflections, and busy periods.
"""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from masir_api.schemas.library import WebAddress


class WeeklyTaskResponse(BaseModel):
    """Weekly task schema."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    weekly_plan_id: UUID
    milestone_id: UUID | None = None
    resource_id: UUID | None = None
    title: str
    description: str | None = None
    estimated_hours: float
    order_index: int
    status: Literal["pending", "completed", "skipped", "alternative"]
    completed_at: datetime | None = None
    is_carried_over: bool = False
    is_own: bool = Field(False, description="Added by the person, not by the roadmap")
    library_item_id: UUID | None = None
    actual_minutes: int | None = None
    note: str | None = None
    day: int | None = Field(None, description="Day of the week; Saturday is 0")
    important: bool = False
    url: str | None = None


class TaskChange(BaseModel):
    """Arranging a week: only what is sent changes."""

    day: int | None = Field(None, ge=0, le=6, description="Saturday is 0; null: no fixed day")
    important: bool = False


class OwnTaskRequest(BaseModel):
    """A task the person adds: a title, or something of their own library."""

    title: str | None = Field(None, min_length=2, max_length=255)
    library_item_id: UUID | None = None
    estimated_hours: float = Field(1, ge=0.5, le=20)
    day: int | None = Field(None, ge=0, le=6, description="Day of the week; Saturday is 0")
    important: bool = False
    url: WebAddress | None = Field(None, description="Where the work is")

    @model_validator(mode="after")
    def named(self) -> "OwnTaskRequest":
        if not self.title and not self.library_item_id:
            raise ValueError("Give a title or choose something of your library")
        return self


class WeeklyTaskCompleteRequest(BaseModel):
    """Request to update completion status of a weekly task."""
    status: Literal["completed", "skipped", "alternative"] = "completed"
    alternative_resource_id: UUID | None = None
    actual_minutes: int | None = Field(None, ge=1, le=6000, description="Time really spent")
    note: str | None = Field(None, max_length=500)


class SuggestedBusyPeriod(BaseModel):
    """An occasion in this week. Nothing changes until the person marks the week busy."""

    reason: Literal["nowruz", "exams", "ramadan"]
    name_fa: str
    name_en: str
    suggested_capacity: Literal[0, 25, 50]


class WeeklyPlanResponse(BaseModel):
    """Complete weekly plan with sequenced tasks and Jalali week metadata."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    goal_id: UUID
    week_year: int
    week_number: int = Field(..., ge=1, le=53)
    week_code: str = Field(description="e.g. 1405-W28")
    start_date: date
    end_date: date
    status: Literal["pending", "active", "completed", "busy"]
    capacity_percentage: Literal[0, 25, 50, 100]
    reflection_difficulty: Literal["easy", "normal", "hard"] | None = None
    reflection_note: str | None = None
    target_hours: float
    completed_hours: float
    suggested_busy: SuggestedBusyPeriod | None = None
    tasks: list[WeeklyTaskResponse] = Field(default_factory=list)


class WeeklyReflectionRequest(BaseModel):
    """Blameless end-of-week reflection submission."""
    reflection_difficulty: Literal["easy", "normal", "hard"]
    reflection_note: str | None = Field(None, max_length=2000)


class BusyPeriodCreateRequest(BaseModel):
    """Request to mark a week or date range as busy with reduced capacity."""
    capacity_percentage: Literal[0, 25, 50]
    reason: Literal["exams", "travel", "holidays", "personal", "nowruz", "ramadan"]
    start_date: date | None = None
    end_date: date | None = None


class BusyPeriodResponse(BaseModel):
    """Response model for scheduled busy period."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    goal_id: UUID
    start_date: date
    end_date: date
    capacity_percentage: int
    reason: str
    is_suggested: bool
    is_accepted: bool


class NewEstimate(BaseModel):
    """New delivery estimate range following schedule adjustment."""
    min_weeks: int
    max_weeks: int


class BusyWeekResponse(BaseModel):
    """Outcome of marking a week as busy."""
    week_updated: bool
    roadmap_adjusted: bool
    new_estimate: NewEstimate | None = None


class AdaptiveReplanningSuggestionResponse(BaseModel):
    """Blameless suggestion when 2 consecutive weeks are <50% or 3 hard reflections occur."""
    should_replan: bool
    reason: str | None = None
    consecutive_low_weeks: int = 0
    hard_reflection_count: int = 0
    suggested_capacity_hours: float | None = None
