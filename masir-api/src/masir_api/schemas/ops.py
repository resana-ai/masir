"""What Resana staff see and do."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, model_validator


class BrokenLinkReportItem(BaseModel):
    id: UUID
    resource_id: UUID
    resource_title: str
    resource_url: str
    resource_status: str
    reported_at: datetime
    status: Literal["pending", "resolved"]
    notes: str | None = Field(description="The reporter's reason, or how it was resolved")


class ResolveReportRequest(BaseModel):
    action: Literal["replace_url", "mark_broken", "dismiss"]
    new_url: HttpUrl | None = None
    resolution_notes: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def _url_for_replacement(self) -> "ResolveReportRequest":
        if (self.action == "replace_url") != (self.new_url is not None):
            raise ValueError("new_url goes with replace_url, and only with it")
        return self


class ResolveReportResponse(BaseModel):
    report_id: UUID
    status: Literal["resolved"] = "resolved"
    action_taken: str
    updated_at: datetime


class CounterfactualAuditLog(BaseModel):
    id: UUID
    audit_date: datetime
    total_resources_audited: int
    skills_audited: int
    affiliate_bias_detected: bool
    violations_count: int
    passed_neutrality_check: bool | None = Field(description="null when there was nothing to audit")


class DemandRefreshResponse(BaseModel):
    role_id: UUID
    sample_size: int
    insufficient_data: bool
    computed_at: datetime
