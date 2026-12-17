"""The person's plan as Resana Core knows it, and their use of the limited features."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class SubscriptionResponse(BaseModel):
    plan_id: str
    plan_name: dict[Literal["fa", "en"], str]
    source: Literal["organization", "default"]
    org_id: str | None = None
    limits: dict[str, Any] = Field(description="Limits from Core; null means unlimited")


class QuotaMetricStatus(BaseModel):
    metric: str
    used: int
    limit: int | None = Field(description="null means unlimited")
    remaining: int | None
    unlimited: bool = False


class UserQuotaStatusResponse(BaseModel):
    tier: str
    period_key: str
    active_goals: QuotaMetricStatus
    roadmap_reviews: QuotaMetricStatus
    resource_saves: QuotaMetricStatus
    sms_reminders: QuotaMetricStatus
