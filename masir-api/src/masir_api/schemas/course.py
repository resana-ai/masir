"""Course sources, practice exercises and courses inside a plan."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from masir_api.schemas.library import Format, WebAddress
from masir_api.schemas.resource import LearningResourceResponse


class SourceState(BaseModel):
    """A course site and when it was last read."""

    key: str
    name_fa: str
    name_en: str
    website: str
    allowed: bool = Field(description="False: the site's own terms do not let Masir read it")
    enabled: bool
    status: Literal["never", "ok", "partial", "failed", "stopped", "closed"] = Field(
        description="partial: pages are left for the next reading; stopped: the site changed or closed this address"
    )
    error: str | None = None
    last_success: datetime | None = None
    last_try: datetime | None = None
    next_at: datetime | None = None
    courses: int = 0
    exercises: int = 0


class PublicSource(BaseModel):
    key: str
    name_fa: str
    name_en: str
    website: str
    status: Literal["never", "ok", "partial", "failed", "stopped", "closed"]
    last_success: datetime | None
    courses: int
    exercises: int


class SourceSwitch(BaseModel):
    enabled: bool


ExerciseLevel = Literal["easy", "medium", "hard"]


class ExerciseResponse(BaseModel):
    """An exercise on its own site. Masir keeps no text of it."""

    id: UUID
    source: str
    title: str
    url: str
    level: ExerciseLevel | None
    topics: list[str]
    solved: int | None = Field(description="People who solved it, as the site counted on read_at")
    tried: int | None
    read_at: datetime
    skill_ids: list[UUID]


class ExerciseList(BaseModel):
    exercises: list[ExerciseResponse]
    total: int
    page: int
    page_size: int


class PracticeResponse(BaseModel):
    exercise: ExerciseResponse
    added_at: datetime
    done_at: datetime | None = Field(description="When the person said they did it")


class PracticeAdd(BaseModel):
    exercise_id: UUID


class PracticeChange(BaseModel):
    done: bool


class CourseChoice(BaseModel):
    """Put a course of the catalogue into a milestone, or in the place of another one."""

    resource_id: UUID
    instead_of: UUID | None = None


class CourseOption(BaseModel):
    course: LearningResourceResponse
    cheaper: bool = Field(description="Its known price is lower than the known price of the present course")
    shorter: bool
    persian: bool


class LinkRequest(BaseModel):
    url: WebAddress


class LinkFacts(BaseModel):
    """What a page says about itself. Nothing is stored until the person adds it."""

    url: str
    title: str | None
    author: str | None
    format: Format | None
    minutes: int | None
    already: UUID | None = Field(description="The same address in the catalogue")


class CourseStart(BaseModel):
    resource_id: UUID
