"""
Pydantic v2 schemas for roadmaps, milestones, practice projects, and version tracking.

Features:
- Roadmap creation and management schemas
- Milestone planning with "I can..." outcomes
- Practice project specifications and evidence submission
- Version history and comparison schemas
- Range-based time estimates (never single points)
"""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


# Practice Project Schemas
class DeliverableItem(BaseModel):
    """Individual deliverable item in a practice project."""

    id: str = Field(..., description="Unique deliverable identifier")
    item: str = Field(..., min_length=1, max_length=200, description="Deliverable description")
    completed: bool = Field(False, description="Completion status")
    notes: str | None = Field(None, description="Additional notes or evidence")


class ExampleProject(BaseModel):
    """Example project for inspiration."""

    title: str = Field(..., min_length=1, max_length=200)
    url: str = Field(..., description="Reference URL")
    description: str = Field(..., min_length=1, max_length=500)
    difficulty_level: int = Field(..., ge=1, le=4, description="Project complexity level")


class PracticeProjectBase(BaseModel):
    """Base practice project schema."""

    title: str = Field(..., min_length=1, max_length=200)
    brief: str = Field(..., min_length=1, description="Project brief description")
    detailed_requirements: str = Field(..., min_length=1, description="Detailed project requirements")
    difficulty_level: int = Field(..., ge=1, le=4, description="Project difficulty (1-4)")
    estimated_hours: int = Field(..., ge=1, description="Estimated completion hours")
    reinforced_skill_ids: list[UUID] = Field(default_factory=list, description="Skills reinforced by project")
    deliverables: list[DeliverableItem] = Field(default_factory=list, description="Project deliverables checklist")
    example_projects: list[ExampleProject] = Field(default_factory=list, description="Inspiration examples")


class PracticeProjectCreate(PracticeProjectBase):
    """Schema for creating a practice project."""
    pass


Criterion = Literal["works", "explained", "checked", "shown"]


class ProjectWork(BaseModel):
    """Where the person is with a project. It replaces what was saved before."""

    done: list[str] = Field(description="Ids of the finished steps", max_length=50)
    self_check: dict[Criterion, Annotated[int, Field(ge=0, le=2)]]
    result_url: HttpUrl | None = Field(None, description="Where the result can be seen")


class PracticeProjectResponse(PracticeProjectBase):
    """Schema for practice project in responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    milestone_id: UUID
    status: Literal["not_started", "in_progress", "completed", "submitted"]
    self_check: dict[Criterion, int] = Field(description="The person's own view: 0 not yet, 1 partly, 2 yes")
    result_url: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


# Project Evidence Schemas
class ProjectEvidenceCreate(BaseModel):
    """Schema for submitting project evidence."""

    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, description="Evidence description")
    evidence_type: Literal["repository", "portfolio", "demo", "documentation", "other"]
    portfolio_url: str | None = Field(None, max_length=500, description="Portfolio URL")
    repository_url: str | None = Field(None, max_length=500, description="Code repository URL")
    demo_url: str | None = Field(None, max_length=500, description="Live demo URL")
    completion_notes: str | None = Field(None, description="Project completion notes")
    challenges_faced: str | None = Field(None, description="Challenges encountered")
    lessons_learned: str | None = Field(None, description="Key learnings")
    completed_deliverables: list[str] = Field(default_factory=list, description="Completed deliverable IDs")


class ProjectEvidenceResponse(ProjectEvidenceCreate):
    """Schema for project evidence in responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    practice_project_id: UUID
    user_id: str
    submitted_at: datetime
    updated_at: datetime


# Learning Resource Reference
class LearningResourceReference(BaseModel):
    """A catalogue resource inside a milestone. Its live price and access are in ``GET /resources/{id}``."""

    resource_id: UUID = Field(..., description="Catalog resource ID")
    title: str
    url: str
    language: str
    resource_type: str = Field(..., description="Resource type from catalog")
    priority: int = Field(1, ge=1, le=3, description="Priority (1=essential, 2=recommended, 3=optional)")
    estimated_hours: int | None = Field(None, ge=1, description="Study hours, when the catalogue knows them")
    is_free: bool


# Milestone Schemas
class MilestoneBase(BaseModel):
    """Base milestone schema."""

    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, description="Milestone description")
    outcome_statement_fa: str = Field(..., description="Persian 'I can...' outcome statement")
    outcome_statement_en: str = Field(..., description="English 'I can...' outcome statement")
    sequence_order: int = Field(..., ge=0, description="Order within roadmap")
    prerequisite_milestone_ids: list[UUID] = Field(default_factory=list, description="Required prerequisite milestones")
    skill_ids: list[UUID] = Field(..., min_length=1, description="Skills covered by this milestone")
    target_skill_level: int = Field(..., ge=1, le=4, description="Target proficiency level")
    estimated_hours_min: int = Field(..., ge=1, description="Minimum estimated hours")
    estimated_hours_max: int = Field(..., description="Maximum estimated hours")
    learning_resources: list[LearningResourceReference] = Field(default_factory=list, description="Catalog-validated resources")

    model_config = ConfigDict(
        # Validate estimated_hours_max >= estimated_hours_min
        json_schema_extra={
            "examples": [{
                "title": "Master Python Fundamentals",
                "description": "Learn core Python concepts including variables, functions, and control flow",
                "outcome_statement_fa": "می‌توانم برنامه‌های سادهٔ پایتون بنویسم و مفاهیم اصلی را به کار ببرم",
                "outcome_statement_en": "I can write simple Python programs and apply core concepts",
                "sequence_order": 0,
                "skill_ids": ["550e8400-e29b-41d4-a716-446655440000"],
                "target_skill_level": 2,
                "estimated_hours_min": 30,
                "estimated_hours_max": 50
            }]
        }
    )


class MilestoneCreate(MilestoneBase):
    """Schema for creating a milestone."""
    pass


class MilestoneUpdate(BaseModel):
    """Schema for updating a milestone."""

    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, min_length=1)
    estimated_hours_min: int | None = Field(None, ge=1)
    estimated_hours_max: int | None = Field(None, ge=1)
    status: Literal["not_started", "in_progress", "completed", "skipped"] | None = None


class MilestoneResponse(MilestoneBase):
    """Schema for milestone in responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    roadmap_id: UUID
    status: Literal["not_started", "in_progress", "completed", "skipped"]
    completion_percentage: float = Field(..., ge=0.0, le=100.0)
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    practice_projects: list[PracticeProjectResponse] = Field(default_factory=list)


# Roadmap Schemas
class RoadmapGenerationOptions(BaseModel):
    """Options for roadmap generation."""

    include_practice_projects: bool = Field(True, description="Include practice projects in milestones")
    max_weeks: int = Field(104, ge=1, le=104, description="Longest acceptable roadmap; 104 weeks is the ceiling")
    language_preference: Literal["fa", "en"] = Field("fa", description="Preferred language of texts and resources")
    focus_skill_ids: list[UUID] = Field(default_factory=list, max_length=20, description="Skills to teach first")


class RoadmapCreateRequest(BaseModel):
    """Request payload for creating a new roadmap."""

    goal_id: UUID = Field(..., description="Target career goal ID")
    mode: Literal["full", "simple"] = Field(
        "full", description="full words the milestones with AI and falls back to simple when AI is unavailable"
    )
    options: RoadmapGenerationOptions = Field(default_factory=RoadmapGenerationOptions)


class RoadmapJobResponse(BaseModel):
    """A roadmap being generated. Poll ``GET /jobs/{job_id}``."""

    job_id: UUID
    status: Literal["queued", "in_progress", "completed", "failed"]
    message: str


class RoadmapSummary(BaseModel):
    """High-level roadmap summary statistics."""

    total_milestones: int = Field(..., ge=0)
    total_skills: int = Field(..., ge=0)
    total_practice_projects: int = Field(..., ge=0)
    estimated_total_hours_min: int = Field(..., ge=0, description="Minimum total estimated hours")
    estimated_total_hours_max: int = Field(..., ge=0, description="Maximum total estimated hours")
    completion_percentage: float = Field(..., ge=0.0, le=100.0)


class RoadmapResponse(BaseModel):
    """Complete roadmap response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: str
    goal_id: UUID
    title: str
    description: str | None
    generation_mode: Literal["full", "simple"]
    status: Literal["draft", "active", "completed", "abandoned"]

    # Constitutional range estimates (never single points)
    estimated_weeks_min: int = Field(..., ge=1, description="Minimum estimated weeks")
    estimated_weeks_max: int = Field(..., le=104, description="Maximum estimated weeks (Constitutional ceiling)")

    version: int = Field(..., ge=1)
    parent_roadmap_id: UUID | None
    generated_at: datetime
    generated_by: str

    summary: RoadmapSummary
    milestones: list[MilestoneResponse] = Field(default_factory=list, description="Ordered milestones")

    # Completion tracking
    completion_percentage: float = Field(..., ge=0.0, le=100.0)
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class RoadmapListResponse(BaseModel):
    """Response for listing user roadmaps."""

    roadmaps: list[RoadmapResponse]
    total_count: int
    active_count: int


# Version History Schemas
# Job Status Schemas
class JobStatusResponse(BaseModel):
    """Status response for background jobs."""

    job_id: UUID
    status: Literal["queued", "in_progress", "completed", "failed", "cancelled"]
    progress_percentage: float = Field(..., ge=0.0, le=100.0)
    message: str
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None
    result_id: UUID | None = Field(None, description="Roadmap ID if generation succeeded")
    ai_answered: bool | None = Field(None, description="False: AI wording was asked for and the planner's own is used")
    error_code: str | None = Field(None, description="Problem slug when generation failed, e.g. plan-infeasible")
    error_details: str | None = Field(None, description="Error message if generation failed")


# Milestone Editing Schemas
class MilestoneSwapRequest(BaseModel):
    """Request to swap milestone positions."""

    from_sequence_order: int = Field(..., ge=0)
    to_sequence_order: int = Field(..., ge=0)


class MilestoneCompleteRequest(BaseModel):
    project_url: HttpUrl | None = Field(None, description="Link to the finished project, when there is one")


class PrerequisiteValidationResponse(BaseModel):
    """Response for prerequisite validation."""

    valid: bool
    violations: list[str] = Field(default_factory=list, description="List of prerequisite violations")
    suggestions: list[str] = Field(default_factory=list, description="Suggestions to fix violations")
