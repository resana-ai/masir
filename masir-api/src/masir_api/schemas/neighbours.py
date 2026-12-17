"""What other Resana products offer for a goal, and what they told Masir about a person."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, field_validator


class Counted(BaseModel):
    count: int = Field(..., ge=1)
    more: bool = Field(..., description="There are more than were counted")
    url: str


class OpeningSkill(BaseModel):
    skill_id: UUID
    skill_name_fa: str
    skill_name_en: str
    count: int = Field(..., description="Openings read that name this skill")


class Openings(BaseModel):
    """Open postings in Jaryan for the role's titles, read now."""

    count: int
    more: bool
    newest_at: datetime | None
    url: str
    skills: list[OpeningSkill]


class SkillHelp(BaseModel):
    skill_id: UUID
    skill_name_fa: str
    skill_name_en: str
    tests: Counted | None
    mentors: Counted | None


class Practice(BaseModel):
    url: str
    completed: int = Field(..., description="Practice interviews finished since the goal was made")
    last_at: datetime | None


class MilestoneOffer(BaseModel):
    """Where Vitrin asks the person about the skills of a finished milestone."""

    url: str | None = Field(..., description="Null when Vitrin is not installed")


class Opportunities(BaseModel):
    """A product that is not registered or did not answer is missing here, never guessed."""

    checked_at: datetime
    openings: Openings | None
    matched_openings: int = Field(
        ..., description="Openings the person's own Jaryan alerts found since the goal was made"
    )
    skills: list[SkillHelp]
    practice: Practice | None


Source = Literal["milestone", "tavan_badge", "tajrobe_session", "sohbat_practice", "jaryan_match"]


class Evidence(BaseModel):
    """One thing Masir knows from an event: where it came from and when."""

    id: UUID
    source: Source
    received_at: datetime
    skill_name_fa: str | None
    skill_name_en: str | None
    level: int | None
    url: str | None = Field(None, description="The badge's own page")


class HistoryEntry(Evidence):
    skill_id: UUID | None
    title: str | None
    editable: bool
    version: int | None
    updated_at: datetime | None


class EvidenceSkill(BaseModel):
    id: UUID
    name_fa: str
    name_en: str


class EvidencePage(BaseModel):
    items: list[HistoryEntry]
    skills: list[EvidenceSkill]
    total: int
    page: int
    limit: int


class ProjectLink(BaseModel):
    version: int = Field(ge=1)
    url: HttpUrl

    @field_validator("url")
    @classmethod
    def check_project_url(cls, value: HttpUrl) -> HttpUrl:
        if value.username or value.password or len(str(value)) > 500:
            raise ValueError("Use a project link with no embedded credentials and at most 500 characters")
        return value


class PathGap(BaseModel):
    skill_id: UUID
    skill_name_fa: str
    skill_name_en: str
    importance: Literal["essential", "bonus"]
    current_level: int
    required_level: int
    shared: bool = Field(..., description="Missing for every compared role: learning it helps all of them")


class ComparedPath(BaseModel):
    role_id: UUID
    role_slug: str
    role_title_fa: str
    role_title_en: str
    goal_id: UUID | None = Field(..., description="The person's running goal for this role")
    readiness_percentage: float = Field(..., description="Share of the essential skills at the needed level")
    gaps: list[PathGap]
    hours: int = Field(..., description="Estimated study hours for all missing skills")
    weeks: int = Field(..., description="Those hours at the given hours a week")
    openings: Openings | None = Field(..., description="Null when Jaryan is not installed or did not answer")


class PathComparison(BaseModel):
    weekly_hours: int
    checked_at: datetime
    paths: list[ComparedPath]
