"""
Pydantic v2 schemas package for Masir API.
"""

from masir_api.schemas.goal import (
    GoalCreateRequest,
    GoalListResponse,
    GoalResponse,
    GoalUpdateRequest,
    SkillGapItem,
    SkillGapResponse,
    SkillGapSummary,
)
from masir_api.schemas.readiness import (
    CoveredSkillItem,
    HistoricalReadinessPoint,
    MissingSkillItem,
    NextStepRecommendation,
    ReadinessReportResponse,
)
from masir_api.schemas.role import (
    MarketDemandResponse,
    MarketSummary,
    ObservationWindow,
    Pagination,
    RoleDetailResponse,
    RoleListResponse,
    RoleResponse,
    RoleSkillRequirementSchema,
    SkillDemandItem,
)
from masir_api.schemas.skill import (
    ICanStatement,
    SkillAssessmentInfo,
    SkillAutocompleteItem,
    SkillAutocompleteResponse,
    SkillCreate,
    SkillResponse,
    UserSkillAssessmentItem,
    UserSkillAssessmentRequest,
    UserSkillResponse,
    UserSkillsListResponse,
)

__all__ = [
    "CoveredSkillItem",
    # Goal schemas
    "GoalCreateRequest",
    "GoalListResponse",
    "GoalResponse",
    "GoalUpdateRequest",
    "HistoricalReadinessPoint",
    "ICanStatement",
    "MarketDemandResponse",
    "MarketSummary",
    # Readiness schemas
    "MissingSkillItem",
    "NextStepRecommendation",
    "ObservationWindow",
    "Pagination",
    "ReadinessReportResponse",
    "RoleDetailResponse",
    "RoleListResponse",
    # Role schemas
    "RoleResponse",
    "RoleSkillRequirementSchema",
    "SkillAssessmentInfo",
    "SkillAutocompleteItem",
    "SkillAutocompleteResponse",
    "SkillCreate",
    "SkillDemandItem",
    "SkillGapItem",
    "SkillGapResponse",
    "SkillGapSummary",
    # Skill schemas
    "SkillResponse",
    "UserSkillAssessmentItem",
    "UserSkillAssessmentRequest",
    "UserSkillResponse",
    "UserSkillsListResponse",
]
