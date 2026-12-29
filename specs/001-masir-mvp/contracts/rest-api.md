# REST API Contract

**Version**: 1.0.0 | **Generated**: 2026-10-05 | **Feature**: Masir MVP

## Base Configuration

```yaml
openapi: 3.1.0
info:
  title: Masir API
  version: 1.0.0
  description: Career path planning platform API
  contact:
    name: Masir Team
    url: https://masir.resana.ai
servers:
  - url: https://masir.resana.ai/api/v1
    description: Production
  - url: https://staging-masir.resana.ai/api/v1
    description: Staging
```

## Authentication

All authenticated endpoints require:
```http
Authorization: Bearer <resana_platform_token>
X-User-ID: <resana_user_id>
```

## Core Endpoints

### Role Discovery & Market Data

```yaml
# GET /roles
# Public endpoint for role search and discovery
responses:
  200:
    content:
      application/json:
        schema:
          type: object
          properties:
            roles:
              type: array
              items: $ref: '#/components/schemas/Role'
            pagination: $ref: '#/components/schemas/Pagination'
parameters:
  - name: q
    in: query
    description: Search term (Persian, English, Finglish)
  - name: level
    in: query
    schema:
      type: string
      enum: [intern, junior, mid, senior]
  - name: category
    in: query
    description: Role category filter

# GET /roles/{slug}
# Public role page with market summary
responses:
  200:
    content:
      application/json:
        schema: $ref: '#/components/schemas/RoleDetail'

# GET /roles/{role_id}/market
# Market demand data for a specific role
security:
  - bearerAuth: []
responses:
  200:
    content:
      application/json:
        schema:
          type: object
          properties:
            skill_demands:
              type: array
              items:
                type: object
                properties:
                  skill_id: {type: string, format: uuid}
                  skill_name_fa: {type: string}
                  skill_name_en: {type: string}
                  demand_percentage: {type: number, minimum: 0, maximum: 100}
                  sample_size: {type: integer, minimum: 1}
                  observation_window: 
                    type: object
                    properties:
                      start_date: {type: string, format: date}
                      end_date: {type: string, format: date}
                  data_source: {type: string, enum: [resana, jaryan_mirror]}
            market_summary:
              type: object
              properties:
                total_postings: {type: integer}
                cities: {type: array, items: {type: string}}
                remote_percentage: {type: number}
                insufficient_data: {type: boolean}
```

### Goals & Skill Assessment

```yaml
# POST /goals
# Create a new career goal
security:
  - bearerAuth: []
requestBody:
  content:
    application/json:
      schema:
        type: object
        required: [role_id, weekly_hours]
        properties:
          role_id: {type: string, format: uuid}
          weekly_hours: {type: integer, minimum: 2, maximum: 40}
          target_readiness: {type: number, minimum: 0.5, maximum: 0.9, default: 0.7}
          start_date: {type: string, format: date}
responses:
  201:
    content:
      application/json:
        schema: $ref: '#/components/schemas/Goal'
  400:
    content:
      application/problem+json:
        schema: $ref: '#/components/schemas/ProblemDetail'
        example:
          type: https://masir.resana.ai/problems/quota-exceeded
          title: Goal Limit Exceeded
          detail: Free accounts are limited to 1 active goal
          instance: /api/v1/goals

# GET /goals/{goal_id}/gaps
# Skill gap analysis for a goal
security:
  - bearerAuth: []
responses:
  200:
    content:
      application/json:
        schema:
          type: object
          properties:
            gaps:
              type: array
              items:
                type: object
                properties:
                  skill_id: {type: string, format: uuid}
                  skill_name: {type: string}
                  current_level: {type: integer, minimum: 0, maximum: 4}
                  required_level: {type: integer, minimum: 1, maximum: 4}
                  priority_score: {type: number}
                  importance: {type: string, enum: [essential, bonus]}
                  reason: {type: string}
```

### Roadmap Generation & Management

```yaml
# POST /roadmaps
# Generate a new roadmap for a goal
security:
  - bearerAuth: []
requestBody:
  content:
    application/json:
      schema:
        type: object
        required: [goal_id]
        properties:
          goal_id: {type: string, format: uuid}
          preferences:
            type: object
            properties:
              free_only: {type: boolean, default: false}
              persian_first: {type: boolean, default: true}
              format_preference: 
                type: array
                items: {type: string, enum: [video, text, interactive]}
responses:
  202:
    description: Roadmap generation started
    content:
      application/json:
        schema:
          type: object
          properties:
            job_id: {type: string, format: uuid}
            estimated_completion: {type: string, format: date-time}
  409:
    content:
      application/problem+json:
        schema:
          type: object
          properties:
            type: {type: string, const: "https://masir.resana.ai/problems/plan-infeasible"}
            title: {type: string, const: "Roadmap Infeasible"}
            detail: {type: string}
            weeks_required: {type: integer}
            suggestions: {type: array, items: {type: string}}

# GET /roadmaps/{roadmap_id}
# Retrieve roadmap with milestones
security:
  - bearerAuth: []
responses:
  200:
    content:
      application/json:
        schema: $ref: '#/components/schemas/RoadmapDetail'

# PUT /roadmaps/{roadmap_id}/milestones/{milestone_id}
# Edit milestone (reorder, swap resources)
security:
  - bearerAuth: []
requestBody:
  content:
    application/json:
      schema:
        type: object
        properties:
          order_index: {type: integer, minimum: 0}
          resource_swaps:
            type: array
            items:
              type: object
              properties:
                old_resource_id: {type: string, format: uuid}
                new_resource_id: {type: string, format: uuid}
responses:
  200:
    content:
      application/json:
        schema: $ref: '#/components/schemas/Milestone'
  400:
    content:
      application/problem+json:
        example:
          type: https://masir.resana.ai/problems/prerequisite-violation
          title: Prerequisite Violation
          detail: Cannot move milestone before its prerequisites
          prerequisite_milestones: ["uuid1", "uuid2"]
```

### Weekly Planning

```yaml
# GET /weekly-plans/{year}/{week}
# Get Jalali weekly plan (e.g., /weekly-plans/1405/28)
security:
  - bearerAuth: []
responses:
  200:
    content:
      application/json:
        schema:
          type: object
          properties:
            week_year: {type: integer}
            week_number: {type: integer, minimum: 1, maximum: 53}
            status: {type: string, enum: [pending, active, completed, busy]}
            capacity_percentage: {type: integer, enum: [0, 25, 50, 100]}
            tasks:
              type: array
              items: $ref: '#/components/schemas/WeeklyTask'

# POST /weekly-plans/{year}/{week}/tasks/{task_id}/complete
# Mark a task as completed
security:
  - bearerAuth: []
requestBody:
  content:
    application/json:
      schema:
        type: object
        properties:
          status: {type: string, enum: [completed, skipped, alternative]}
          alternative_resource_id: {type: string, format: uuid}
responses:
  200:
    content:
      application/json:
        schema: $ref: '#/components/schemas/WeeklyTask'

# POST /weekly-plans/{year}/{week}/busy
# Mark week as busy with reduced capacity
security:
  - bearerAuth: []
requestBody:
  content:
    application/json:
      schema:
        type: object
        required: [capacity_percentage, reason]
        properties:
          capacity_percentage: {type: integer, enum: [0, 25, 50]}
          reason: {type: string, enum: [exams, travel, holidays, personal]}
responses:
  200:
    content:
      application/json:
        schema:
          type: object
          properties:
            week_updated: {type: boolean}
            roadmap_adjusted: {type: boolean}
            new_estimate: 
              type: object
              properties:
                min_weeks: {type: integer}
                max_weeks: {type: integer}
```

### Progress Tracking

```yaml
# POST /milestones/{milestone_id}/evidence
# Submit evidence for milestone completion
security:
  - bearerAuth: []
requestBody:
  content:
    multipart/form-data:
      schema:
        type: object
        required: [evidence_type]
        properties:
          evidence_type: {type: string, enum: [self_check, project_link]}
          project_url: {type: string, format: uri}
          checklist_completion: {type: string} # JSON string
responses:
  201:
    content:
      application/json:
        schema: $ref: '#/components/schemas/ProjectEvidence'

# GET /goals/{goal_id}/readiness
# Current job market readiness assessment
security:
  - bearerAuth: []
responses:
  200:
    content:
      application/json:
        schema:
          type: object
          properties:
            readiness_percentage: 
              type: number
              minimum: 0
              maximum: 100
              description: "Percentage of job requirements covered, not employment probability"
            sample_size: {type: integer, minimum: 1}
            missing_skills:
              type: array
              items:
                type: object
                properties:
                  skill_id: {type: string, format: uuid}
                  skill_name: {type: string}
                  required_level: {type: integer}
                  current_level: {type: integer}
            threshold_reached: {type: boolean}
            next_steps:
              type: array
              items: {type: string}
```

### User Management

```yaml
# GET /me
# Current user profile and preferences
security:
  - bearerAuth: []
responses:
  200:
    content:
      application/json:
        schema: $ref: '#/components/schemas/UserProfile'

# GET /me/export
# Export all user data (72-hour SLA)
security:
  - bearerAuth: []
responses:
  200:
    content:
      application/json:
        schema:
          type: object
          properties:
            export_id: {type: string, format: uuid}
            estimated_completion: {type: string, format: date-time}
            download_url: {type: string, format: uri}

# DELETE /me
# Request account deletion (72-hour SLA)
security:
  - bearerAuth: []
responses:
  202:
    content:
      application/json:
        schema:
          type: object
          properties:
            deletion_id: {type: string, format: uuid}
            scheduled_completion: {type: string, format: date-time}
            cancellation_deadline: {type: string, format: date-time}
```

## Error Handling

All errors follow RFC 9457 Problem Details:

```yaml
components:
  schemas:
    ProblemDetail:
      type: object
      required: [type, title]
      properties:
        type: 
          type: string
          format: uri
          description: "URI identifying the problem type"
        title: 
          type: string
          description: "Human-readable summary"
        status: 
          type: integer
          description: "HTTP status code"
        detail: 
          type: string
          description: "Human-readable explanation"
        instance: 
          type: string
          format: uri
          description: "URI identifying specific occurrence"
```

## Idempotency & Concurrency

- All POST/PUT operations support `Idempotency-Key` header
- ETags provided for resource modification operations
- `If-Match` required for destructive operations
- Cursor-based pagination for all collections

## Rate Limiting

- Standard rate limits: 1000 req/hour per user
- Roadmap generation: 10 req/hour per user
- Export requests: 1 req/day per user
- Bulk operations: 100 req/hour per user

Headers returned:
```http
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1609459200
```