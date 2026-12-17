"""Study groups."""

from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from masir_api.schemas.library import WebAddress


class StudyGroupCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)


class StudyGroupJoin(BaseModel):
    code: str = Field(min_length=4, max_length=40)


class TopicCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    due_on: date
    url: WebAddress | None = None


class TopicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    due_on: date
    url: str | None


class StudyGroupResponse(BaseModel):
    """How many people are in it, never who, and never what they finished."""

    id: UUID
    name: str
    members: int
    capacity: int
    organiser: bool = Field(description="The caller has been in the group longest")
    topics: list[TopicResponse]


class StudyGroupCode(BaseModel):
    id: UUID
    code: str = Field(description="Shown once; a new code ends the old one")
