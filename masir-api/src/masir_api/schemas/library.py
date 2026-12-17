"""A person's own books, courses and articles."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, HttpUrl

Format = Literal["video", "text", "interactive", "book"]
WebAddress = Annotated[HttpUrl, Field(max_length=1000), AfterValidator(str)]


class LibraryItemCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255, description="The title alone, without the author")
    author: str | None = Field(None, max_length=200, description="Who wrote or teaches it, whenever the person says so")
    url: WebAddress | None = None
    format: Format = "book"
    progress: int = Field(0, ge=0, le=100)
    notes: str | None = Field(None, max_length=20_000)


class LibraryItemUpdate(BaseModel):
    """Only the fields that are sent change. A certificate belongs to a finished item."""

    certificate_url: WebAddress | None = None

    title: str = Field("", min_length=2, max_length=255)
    author: str | None = Field(None, max_length=200)
    url: WebAddress | None = None
    format: Format = "book"
    progress: int = Field(0, ge=0, le=100)
    notes: str | None = Field(None, max_length=20_000)


class LibraryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    author: str | None
    url: str | None
    format: Format
    progress: int
    notes: str | None
    resource_id: UUID | None = Field(description="The course of the catalogue the person is following")
    certificate_url: str | None
    finished_at: datetime | None
    created_at: datetime
    updated_at: datetime


class CourseSearchCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    query: str = Field(min_length=1, max_length=600, pattern=r"^[A-Za-z0-9_%.*+&=~-]+$", description="As in the address")


class CourseSearchResponse(CourseSearchCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
