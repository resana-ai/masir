"""
SQLAlchemy models package for Masir API.
"""

from masir_api.models.goal import Goal
from masir_api.models.labour import LabourFigure
from masir_api.models.library import CourseSearch, LibraryItem
from masir_api.models.notification import (
    AntiSpamTracker,
    NudgeKind,
    NudgeSettings,
    UserNotification,
)
from masir_api.models.platform import (
    CalendarFeed,
    Cohort,
    CohortMember,
    Connection,
    OpsLog,
    OutboxEvent,
    PlanChange,
    ProcessedEvent,
    ReadinessSnapshot,
    RequestCount,
    RoadmapJob,
    SkillEvidence,
    ToolCall,
)
from masir_api.models.resource import (
    CourseSource,
    Exercise,
    ExerciseSkill,
    LearningResource,
    MilestoneExercise,
    ResourceProvider,
    ResourceSkillTag,
    UserResourceAction,
)
from masir_api.models.review import ReviewCard, SharedMonth
from masir_api.models.roadmap import Milestone, PracticeProject, ProjectEvidence, Roadmap
from masir_api.models.role import MarketDemandSnapshot, Role, RoleSkillRequirement
from masir_api.models.skill import Skill, UserSkill
from masir_api.models.study_group import StudyGroup, StudyGroupMember, StudyGroupTopic
from masir_api.models.subscription import (
    UserQuotaUsage,
)
from masir_api.models.weekly_plan import BusyPeriod, WeeklyPlan, WeeklyTask

__all__ = [
    "AntiSpamTracker",
    "BusyPeriod",
    "CalendarFeed",
    "Cohort",
    "CohortMember",
    "Connection",
    "CourseSearch",
    "CourseSource",
    "Exercise",
    "ExerciseSkill",
    "Goal",
    "LabourFigure",
    "LearningResource",
    "LibraryItem",
    "MarketDemandSnapshot",
    "Milestone",
    "MilestoneExercise",
    "NudgeKind",
    "NudgeSettings",
    "OpsLog",
    "OutboxEvent",
    "PlanChange",
    "PracticeProject",
    "ProcessedEvent",
    "ProjectEvidence",
    "ReadinessSnapshot",
    "RequestCount",
    "ResourceProvider",
    "ResourceSkillTag",
    "ReviewCard",
    "Roadmap",
    "RoadmapJob",
    "Role",
    "RoleSkillRequirement",
    "SharedMonth",
    "Skill",
    "SkillEvidence",
    "StudyGroup",
    "StudyGroupMember",
    "StudyGroupTopic",
    "ToolCall",
    "UserNotification",
    "UserQuotaUsage",
    "UserResourceAction",
    "UserSkill",
    "WeeklyPlan",
    "WeeklyTask",
]
