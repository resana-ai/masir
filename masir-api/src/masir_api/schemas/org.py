"""Cohorts: what an organisation sees, and what a member controls."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ShareLevel = Literal["aggregate_only", "individual"]

DISCLAIMER_FA = "سازمان فقط آمار گروه‌های ده نفر به بالا را می‌بیند. پیشرفت هر نفر فقط با رضایت خودش دیده می‌شود."
DISCLAIMER_EN = "An organisation sees totals of ten or more members. One member's progress is shown only with their consent."


class CohortCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    role_id: UUID | None = None
    capacity: int = Field(50, ge=1, le=5000)
    valid_days: int = Field(30, ge=1, le=365, description="How long the join code works")


class CohortSummary(BaseModel):
    id: UUID
    name: str
    role_id: UUID | None
    target_role: str | None
    member_count: int
    capacity: int
    status: Literal["active", "closed"]
    expires_at: datetime
    created_at: datetime


class CohortCreated(CohortSummary):
    join_code: str = Field(description="Shown once; it cannot be read again")


class ChallengingSkill(BaseModel):
    skill_id: UUID
    skill_name_fa: str
    skill_name_en: str
    members_missing_percentage: int


class CohortAnalyticsResponse(BaseModel):
    cohort_id: UUID
    cohort_name: str
    member_count: int
    k_anonymity_satisfied: bool
    average_readiness_percentage: int | None = None
    active_weekly_percentage: int | None = Field(None, description="null when it would describe under five people")
    milestone_distribution: dict[str, int | None] | None = Field(
        None, description="Members per number of completed milestones; null marks a hidden small group"
    )
    top_challenging_skills: list[ChallengingSkill] | None = None
    privacy_disclaimer_fa: str = DISCLAIMER_FA
    privacy_disclaimer_en: str = DISCLAIMER_EN


class CohortMemberProgress(BaseModel):
    user_id: str
    joined_at: datetime
    consented_at: datetime | None
    role_id: UUID | None
    readiness_percentage: float | None
    milestones_completed: int
    active_this_week: bool


class CohortJoinRequest(BaseModel):
    code: str = Field(min_length=4, max_length=40)
    share_level: ShareLevel = "aggregate_only"


class SharingUpdate(BaseModel):
    share_level: ShareLevel


class MyCohort(BaseModel):
    cohort_id: UUID
    program_name: str
    organization_name: str | None = Field(description="null when Resana Core could not be asked")
    role_id: UUID | None
    target_role: str | None
    status: Literal["active", "closed"]
    share_level: ShareLevel
    joined_at: datetime
