"""Suggested changes of a plan and the calendar check they can come from."""

from datetime import date, datetime, time
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PlanChangeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    goal_id: UUID
    kind: Literal["missed", "holiday", "calendar"]
    week_year: int
    week_number: int
    before: float = Field(description="Hours planned now; for missed weeks the hours that were not done")
    after: float = Field(description="Hours after the change; for missed weeks the weeks added to the estimate")
    details: dict[str, Any]
    status: Literal["proposed", "accepted", "declined"]
    created_at: datetime
    decided_at: datetime | None


class PlanChangeDecision(BaseModel):
    accept: bool


class CalendarCheckRequest(BaseModel):
    """A calendar file and the times the person can study. The file is read once and not kept."""

    ics: str = Field(min_length=20, max_length=1_000_000)
    weekdays: list[Annotated[int, Field(ge=0, le=6)]] = Field(min_length=1, max_length=7, description="Saturday is 0")
    start: time
    end: time

    @model_validator(mode="after")
    def in_order(self) -> "CalendarCheckRequest":
        if self.end <= self.start:
            raise ValueError("The end must be later than the start")
        return self


class CalendarWeek(BaseModel):
    week_year: int
    week_number: int
    start_date: date
    free_hours: float
    planned_hours: float
