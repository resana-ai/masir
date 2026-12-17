"""
Pydantic schemas for user notification settings and preferences.
"""

from datetime import time
from typing import Literal

from pydantic import BaseModel, Field


class NudgeSettingsResponse(BaseModel):
    user_id: str
    channel: str = Field(default="bale", description="Preferred delivery channel: bale, telegram, email, sms, push")
    locale: str = Field(default="fa", description="Language: fa or en")
    timezone: str = Field(default="Asia/Tehran")

    weekly_plan_enabled: bool = Field(default=True)
    weekly_plan_weekday: int = Field(default=0, ge=0, le=6, description="Jalali weekday (0=Saturday ... 6=Friday)")
    weekly_plan_time: time = Field(default=time(8, 0))

    midweek_enabled: bool = Field(default=True)
    midweek_weekday: int = Field(default=3, ge=0, le=6, description="Jalali weekday (3=Tuesday)")
    midweek_time: time = Field(default=time(19, 0))

    summary_enabled: bool = Field(default=True)
    summary_weekday: int = Field(default=6, ge=0, le=6, description="Jalali weekday (6=Friday)")
    summary_time: time = Field(default=time(20, 0))

    quiet_hours_start: time = Field(default=time(22, 30))
    quiet_hours_end: time = Field(default=time(7, 30))

    sms_enabled: bool = Field(default=False)
    is_paused: bool = Field(default=False, description="1-click pause for all nudges")
    consecutive_unresponded: int = Field(default=0)
    backoff_mode: str = Field(default="normal", description="normal or monthly")

    model_config = {"from_attributes": True}


class NudgeSettingsUpdateRequest(BaseModel):
    channel: Literal["bale", "telegram", "email", "sms", "push", "in_app"] | None = Field(None)
    locale: Literal["fa", "en"] | None = Field(None)
    timezone: str | None = Field(None)

    weekly_plan_enabled: bool | None = Field(None)
    weekly_plan_weekday: int | None = Field(None, ge=0, le=6)
    weekly_plan_time: time | None = Field(None)

    midweek_enabled: bool | None = Field(None)
    midweek_weekday: int | None = Field(None, ge=0, le=6)
    midweek_time: time | None = Field(None)

    summary_enabled: bool | None = Field(None)
    summary_weekday: int | None = Field(None, ge=0, le=6)
    summary_time: time | None = Field(None)

    quiet_hours_start: time | None = Field(None)
    quiet_hours_end: time | None = Field(None)

    sms_enabled: bool | None = Field(None)
    is_paused: bool | None = Field(None)
