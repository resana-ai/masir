# Data Model: Masir MVP

**Generated**: 2026-10-05 | **Feature**: Masir MVP - Career Path Planning Platform

## Core Entities

### User & Authentication
```python
class User:
    id: UUID (PK)
    resana_user_id: str (unique, indexed)
    created_at: datetime
    updated_at: datetime
    preferences: UserPreferences (JSON)
    
class UserPreferences:
    interface_language: Literal["fa", "en"] = "fa"
    calendar_type: Literal["jalali", "gregorian"] = "jalali"
    timezone: str = "Asia/Tehran"
    resource_preferences: ResourcePreferences
    notification_settings: NotificationSettings
    
class Grant:
    id: UUID (PK)
    user_id: UUID (FK → User.id)
    grant_type: Literal["profile_read", "org_share", "jooya_share"]
    granted_at: datetime
    revoked_at: datetime | None
    metadata: dict (JSON)
```

### Skills & Taxonomy
```python
class Skill:
    id: UUID (PK)
    name_fa: str (indexed)
    name_en: str (indexed)
    esco_id: str | None
    isco_code: str | None
    category: str
    level: Literal["basic", "intermediate", "advanced", "expert"]
    created_at: datetime
    
class UserSkill:
    id: UUID (PK)
    user_id: UUID (FK → User.id)
    skill_id: UUID (FK → Skill.id)
    level: int (0-4, self-assessed)
    source: Literal["manual", "profile", "project", "tavan"]
    evidence_url: str | None
    assessed_at: datetime
    
    class Meta:
        unique_together = ["user_id", "skill_id"]
```

### Roles & Market Data
```python
class Role:
    id: UUID (PK)
    slug: str (unique, indexed)
    title_fa: str
    title_en: str
    description_fa: str
    description_en: str
    level: Literal["intern", "junior", "mid", "senior"]
    category: str
    created_at: datetime
    
class RoleSkillRequirement:
    id: UUID (PK)
    role_id: UUID (FK → Role.id)
    skill_id: UUID (FK → Skill.id)
    importance: Literal["essential", "bonus"]
    min_level: int (1-4)
    market_demand: float (0.0-1.0, cached)
    
class MarketDemandSnapshot:
    id: UUID (PK)
    role_id: UUID (FK → Role.id)
    skill_id: UUID (FK → Skill.id)
    demand_percentage: float (0.0-100.0)
    sample_size: int
    observation_start: date
    observation_end: date
    data_source: Literal["resana", "jaryan_mirror"]
    city_filter: str | None
    remote_filter: bool | None
    created_at: datetime
    
    class Meta:
        indexes = ["role_id", "created_at"], ["skill_id", "created_at"]
```

### Goals & Roadmaps
```python
class Goal:
    id: UUID (PK)
    user_id: UUID (FK → User.id)
    role_id: UUID (FK → Role.id)
    status: Literal["active", "paused", "achieved", "abandoned"]
    weekly_hours: int (2-40)
    start_date: date
    target_readiness: float (0.5-0.9, default 0.7)
    created_at: datetime
    updated_at: datetime
    
class Roadmap:
    id: UUID (PK)
    goal_id: UUID (FK → Goal.id)
    version: int (auto-increment per goal)
    status: Literal["draft", "active", "completed", "superseded"]
    estimated_weeks_min: int
    estimated_weeks_max: int
    total_hours: int
    created_at: datetime
    
class Milestone:
    id: UUID (PK)
    roadmap_id: UUID (FK → Roadmap.id)
    skill_id: UUID (FK → Skill.id)
    order_index: int
    title_fa: str
    title_en: str
    outcome_statement_fa: str  # "I can..." statement
    outcome_statement_en: str
    estimated_hours: int
    prerequisite_milestone_ids: list[UUID] (JSON)
    status: Literal["pending", "active", "completed", "skipped"]
    completed_at: datetime | None
    
class PracticeProject:
    id: UUID (PK)
    milestone_id: UUID (FK → Milestone.id, unique)
    title_fa: str
    title_en: str
    brief_fa: str
    brief_en: str
    dataset_url: str | None
    checklist_items: list[str] (JSON)
    
class ProjectEvidence:
    id: UUID (PK)
    milestone_id: UUID (FK → Milestone.id)
    user_id: UUID (FK → User.id)
    evidence_type: Literal["self_check", "project_link", "tavan_result"]
    evidence_url: str | None
    checklist_completion: dict (JSON)  # item_id -> bool
    submitted_at: datetime
```

### Learning Resources
```python
class ResourceProvider:
    id: UUID (PK)
    name: str
    website_url: str
    affiliate_program: bool
    quality_score: float (1.0-5.0)
    
class LearningResource:
    id: UUID (PK)
    provider_id: UUID (FK → ResourceProvider.id)
    title: str
    url: str
    language: Literal["fa", "en", "mixed"]
    format: Literal["video", "text", "interactive", "book"]
    duration_hours: int | None
    price_toman: int | None
    price_usd: float | None
    level: Literal["beginner", "intermediate", "advanced"]
    access_label: Literal["direct", "limited", "fx_payment"]
    is_affiliate: bool
    quality_score: float (1.0-5.0)
    last_checked: datetime
    status: Literal["active", "broken", "blocked"]
    
class ResourceSkillTag:
    id: UUID (PK)
    resource_id: UUID (FK → LearningResource.id)
    skill_id: UUID (FK → Skill.id)
    relevance_score: float (0.0-1.0)
    
class MilestoneResource:
    id: UUID (PK)
    milestone_id: UUID (FK → Milestone.id)
    resource_id: UUID (FK → LearningResource.id)
    order_index: int
    is_primary: bool
```

### Planning & Scheduling
```python
class WeeklyPlan:
    id: UUID (PK)
    goal_id: UUID (FK → Goal.id)
    week_year: int  # Jalali year
    week_number: int  # 1-53
    status: Literal["pending", "active", "completed", "busy"]
    capacity_percentage: int (0, 25, 50, 100)
    reflection_difficulty: Literal["easy", "normal", "hard"] | None
    reflection_note: str | None
    
class WeeklyTask:
    id: UUID (PK)
    weekly_plan_id: UUID (FK → WeeklyPlan.id)
    milestone_id: UUID (FK → Milestone.id)
    resource_id: UUID (FK → LearningResource.id) | None
    title: str
    description: str
    estimated_hours: float
    status: Literal["pending", "completed", "skipped", "alternative"]
    completed_at: datetime | None
    
class BusyPeriod:
    id: UUID (PK)
    goal_id: UUID (FK → Goal.id)
    start_date: date
    end_date: date
    capacity_percentage: int (0, 25, 50)
    reason: Literal["exams", "travel", "holidays", "personal", "nowruz", "ramadan"]
    is_suggested: bool  # Auto-suggested vs user-created
```

### Notifications & Communication
```python
class NotificationTemplate:
    id: UUID (PK)
    template_key: str (unique)
    title_fa: str
    title_en: str
    content_fa: str
    content_en: str
    channel: Literal["in_app", "email", "bale", "telegram", "sms", "push"]
    
class UserNotification:
    id: UUID (PK)
    user_id: UUID (FK → User.id)
    template_key: str
    channel: str
    title: str
    content: str
    variables: dict (JSON)
    scheduled_at: datetime
    sent_at: datetime | None
    read_at: datetime | None
    status: Literal["pending", "sent", "failed", "cancelled"]
    
class AntiSpamTracker:
    id: UUID (PK)
    user_id: UUID (FK → User.id)
    notification_type: str
    last_sent: datetime
    consecutive_unresponded: int
    is_paused: bool
    next_allowed: datetime
```

### Events & Integration
```python
class OutboxEvent:
    id: UUID (PK)
    event_type: str  # "masir.roadmap.created", etc.
    entity_id: UUID
    payload: dict (JSON)
    created_at: datetime
    published_at: datetime | None
    
class ProcessedEvent:
    id: UUID (PK)
    event_id: str (unique)
    source_system: str
    processed_at: datetime
    
    class Meta:
        indexes = ["event_id", "source_system"]
        # Cleanup job removes records older than 7 days
```

### Organizational Features (Post-MVP)
```python
class Organization:
    id: UUID (PK)
    name: str
    domain: str | None
    settings: OrganizationSettings (JSON)
    created_at: datetime
    
class Program:
    id: UUID (PK)
    organization_id: UUID (FK → Organization.id)
    name: str
    capacity: int
    join_code: str (unique)
    suggested_role_ids: list[UUID] (JSON)
    
class Cohort:
    id: UUID (PK)
    program_id: UUID (FK → Program.id)
    name: str
    start_date: date
    end_date: date | None
    
class CohortMembership:
    id: UUID (PK)
    cohort_id: UUID (FK → Cohort.id)
    user_id: UUID (FK → User.id)
    joined_at: datetime
    role: Literal["student", "counselor"]
```

## Database Schema Considerations

### Multi-Tenancy & Security
- All user-scoped tables include Row-Level Security (RLS) policies
- Organizational data uses `tenant_id` for isolation
- Soft foreign keys for cross-service references (avoid tight coupling)

### Performance Optimizations
- Composite indexes on frequently queried combinations
- Partial indexes on status fields (e.g., active goals only)
- JSON columns use GIN indexes for skill arrays and preferences

### Data Retention
- `AntiSpamTracker` cleaned up after 90 days of inactivity
- `ProcessedEvent` cleaned up after 7 days
- `MarketDemandSnapshot` aggregated and archived after 1 year
- User data export includes all related entities in normalized JSON

### Validation Rules
- Weekly hours: 2 ≤ hours ≤ 40
- Skill levels: 0 ≤ level ≤ 4
- Readiness threshold: 0.5 ≤ threshold ≤ 0.9
- Market demand: 0.0 ≤ percentage ≤ 100.0
- Sample size: ≥ 1 (with UI warnings for < 30)

### State Transitions
- Goal: active → {paused, achieved, abandoned}
- Milestone: pending → active → {completed, skipped}
- Roadmap: draft → active → {completed, superseded}
- Weekly tasks: pending → {completed, skipped, alternative}

All entities follow the constitution's privacy and data sovereignty requirements with explicit user consent for data sharing and 72-hour export/deletion capabilities.