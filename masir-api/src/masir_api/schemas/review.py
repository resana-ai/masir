"""Review cards and the review of a month."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CardCreate(BaseModel):
    question: str = Field(min_length=3, max_length=300)
    answer: str = Field(min_length=1, max_length=600)
    quote: str | None = Field(None, max_length=600, description="A line of the item's notes; needed for a card made by AI")
    made_by: Literal["person", "ai"] = "person"


class CardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    item_id: UUID
    question: str
    answer: str
    quote: str | None
    made_by: Literal["person", "ai"]
    box: int = Field(description="0 is new; each time it is known the card waits longer")
    due_on: date
    reviewed_at: datetime | None


class CardDraft(BaseModel):
    question: str
    answer: str
    quote: str = Field(description="Word for word from the notes")


class CardAnswer(BaseModel):
    known: bool


class DueCards(BaseModel):
    due: list[CardResponse]
    total: int
    next_on: date | None = Field(description="When the next card comes back, when none is due")


class MonthMilestone(BaseModel):
    title: str
    completed_on: date
    project_url: str | None


class MonthItem(BaseModel):
    title: str
    finished_on: date
    certificate_url: str | None


class MonthReadiness(BaseModel):
    role_title_fa: str
    role_title_en: str
    first: float
    last: float


class MonthFacts(BaseModel):
    """Counted from what the person recorded. Nothing is estimated and nobody is compared."""

    year: int
    month: int
    starts_on: date
    ends_on: date
    tasks_done: int
    tasks_planned: int
    hours_done: float = Field(description="The minutes the person wrote down, else the planned hours of the finished tasks")
    hours_are_planned: bool = Field(description="At least one finished task has no written time")
    milestones: list[MonthMilestone]
    finished: list[MonthItem]
    readiness: list[MonthReadiness]


class MonthReview(BaseModel):
    facts: MonthFacts
    shared_at: datetime | None


class MonthShare(BaseModel):
    """What the shared page shows. A link in it is shown only when its part is chosen."""

    parts: list[Literal["tasks", "milestones", "finished", "readiness"]] = Field(min_length=1)
    name: str | None = Field(None, max_length=80, description="Shown as the owner; empty shows none")
    note: str | None = Field(None, max_length=1000)


class SharedMonthPage(BaseModel):
    year: int
    month: int
    name: str | None
    note: str | None
    tasks: tuple[int, int] | None = Field(description="Finished and planned")
    milestones: list[MonthMilestone] | None
    finished: list[MonthItem] | None
    readiness: list[MonthReadiness] | None
    shared_at: datetime


class SharedMonthLink(BaseModel):
    token: str = Field(description="Shown once; Masir keeps only its hash")
