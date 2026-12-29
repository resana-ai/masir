# Tasks: Masir MVP - Career Path Planning Platform

**Input**: Design documents from `/specs/001-masir-mvp/` (`spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`, `.specify/memory/constitution.md`)

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included in accordance with Constitution Principle V (Quality Gates & Contract Testing). Contract tests and unit tests are written first.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] [Domain?] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- **[Domain]**: Explicit domain tag (`[BACKEND]` or `[FRONTEND]`)
- Exact file paths included in every description

---

## Phase 1: Setup (Shared Infrastructure)
**Branch:** `phase/setup-infrastructure`

**Purpose**: Project initialization, monorepo workspace setup, tooling, and baseline configurations

- [x] T001 Initialize repository structure and monorepo configuration with `masir-api`, `masir-planner`, `masir-web`, and `shared` packages in `pyproject.toml` and `package.json`
- [x] T002 [P] Configure Python 3.14 development environment with `uv`, `ruff` linting, and `mypy` strict typing in `masir-api/pyproject.toml` and `masir-planner/pyproject.toml`
- [x] T003 [P] Configure Next.js 16 + React 19 + TypeScript 7 with Tailwind CSS 4 and ESLint in `masir-web/package.json` and `masir-web/tailwind.config.ts`
- [x] T004 [P] Copy and configure local fonts (`Vazirmatn`, `Sora`, `IRANYekan`, `Cube`) into `masir-web/public/fonts/` with zero external Google Fonts or CDN dependencies per Constitution Principle III
- [x] T005 [P] Setup Docker multi-stage builds for unprivileged non-root execution (UID 10001) in `docker/api.Dockerfile`, `docker/planner.Dockerfile`, and `docker/web.Dockerfile`
- [x] T006 [P] Configure Docker Compose for local development with PostgreSQL 18, Valkey 9, and Redpanda Kafka in `docker-compose.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)
**Branch:** `phase/foundational-core`

**Purpose**: Core data layer, database migrations, authentication, event outbox, and design tokens that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Setup PostgreSQL async database session engine and schema isolation (`api`, `planner`, `catalog`) in `masir-api/src/masir_api/database.py`
- [X] T008 Configure Alembic migration framework with multi-schema support in `masir-api/alembic.ini` and `masir-api/alembic/env.py`
- [X] T009 [P] Implement RFC 9457 Problem Details error handler middleware in `masir-api/src/masir_api/middleware/problem_details.py`
- [X] T010 [P] Implement Valkey distributed lock, rate-limiting, and idempotency key middleware in `masir-api/src/masir_api/middleware/idempotency.py`
- [X] T011 [P] Implement OAuth Grant verification client (`GET /platform/v1/grants/check`) and bearer token auth in `masir-api/src/masir_api/security/auth.py`
- [X] T012 [P] Implement Transactional Outbox repository and CloudEvents publisher to Kafka in `masir-api/src/masir_api/events/outbox.py`
- [X] T013 [P] Implement idempotent CloudEvent consumer base with 7-day deduplication in `masir-planner/src/planner/events/consumer.py`
- [X] T014 [P] Implement Resana design system CSS tokens for 3 themes (`day`, `night`, `dark-blue`) and RTL/LTR layout in `masir-web/src/app/globals.css` per `docs/rules/design-system-complete.md`
- [X] T015 [P] Implement theme switcher provider and locale detection (`fa` RTL default, `en` LTR) in `masir-web/src/components/theme-provider.tsx` and `masir-web/src/lib/i18n.ts`

**Checkpoint**: Foundation ready — user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Role Discovery & Market Demand View (Priority: P1) 🎯 MVP
**Branch:** `feature/role-discovery-market`

**Goal**: Enable users to search normalized roles (Persian, English, Finglish), view statistically grounded market views (demand %, sample size, observation window, data source), inspect public SEO role pages, and see 3 closest suggested roles based on skills.

**Independent Test**: Query `/api/v1/roles?q=data` to verify search results, fetch `/api/v1/roles/{id}/market` to verify statistical demand data with sample size rules (<30 postings shows insufficient data badge), and visit `/roles/[slug]` to view public role page.

### Tests for User Story 1
- [ ] T016 [P] [US1] Contract test for `GET /roles` and `GET /roles/{role_id}/market` in `masir-api/tests/contract/test_roles_api.py`
- [x] T017 [P] [US1] Unit test for Persian/Arabic character normalization ("ي/ك", ZWNJ, English, Finglish) in `masir-api/tests/unit/test_text_normalizer.py`
- [x] T018 [P] [US1] Unit test for small sample threshold (<30 postings rule and badge) in `masir-planner/tests/unit/test_market_aggregation.py`

### Implementation for User Story 1
- [x] T019 [P] [US1] Create `Role`, `RoleSkillRequirement`, and `MarketDemandSnapshot` SQLAlchemy models with indexes in `masir-api/src/masir_api/models/role.py`
- [x] T020 [P] [US1] Create Pydantic v2 schemas for roles, role details, and market demand in `masir-api/src/masir_api/schemas/role.py`
- [x] T021 [US1] Implement text normalization service (Persian digits, Arabic chars, ZWNJ, fuzzy matching) in `masir-api/src/masir_api/services/normalizer.py`
- [x] T022 [US1] Implement `RoleService` for search, level filtering (intern, junior, mid, senior), and ESCO/ISCO mapping in `masir-api/src/masir_api/services/role_service.py`
- [x] T023 [US1] Implement `MarketDemandService` with 180-day recency weighting, sample size metadata, and 24-hour cache in `masir-api/src/masir_api/services/market_service.py`
- [x] T024 [US1] Implement role suggestion engine (top 3 closest roles with reasons based on skills, no demographic data) in `masir-planner/src/planner/engine/role_suggester.py`
- [x] T025 [US1] Implement FastAPI endpoints for `GET /api/v1/roles`, `GET /api/v1/roles/{slug}`, and `GET /api/v1/roles/{role_id}/market` in `masir-api/src/masir_api/routes/roles.py`
- [ ] T026 [P] [US1] Implement public role discovery search page with pill buttons and responsive cards in `masir-web/src/app/roles/page.tsx`
- [ ] T027 [P] [US1] Implement public role detail page `/roles/[slug]` with SEO metadata, market demand chart, and sample size disclosure badge in `masir-web/src/app/roles/[slug]/page.tsx`
- [ ] T028 [US1] Seed baseline dataset of 30 high-demand roles with ESCO skills and market demand snapshots in `masir-api/scripts/seed_roles.py`

**Checkpoint**: User Story 1 is functional: role search, market demand display with honest statistical sample sizes, and public role pages work independently.

---

## Phase 4: User Story 2 - Current Skills Assessment & Gap Analysis (Priority: P1) 🎯 MVP
**Branch:** `feature/skills-gap-analysis`

**Goal**: Enable users to input their current skills via taxonomy autocomplete or Resana profile import (with Grant), perform 0-to-4 self-assessment via "I can…" statements, and calculate deterministic prioritized skill gaps (`priority = demand × (required − current) × prerequisite_boost`).

**Independent Test**: Post skills assessment via `/api/v1/me/skills`, create goal via `/api/v1/goals`, and fetch `/api/v1/goals/{id}/gaps` to verify deterministic gap ordering and essential vs. bonus skill classification.

### Tests for User Story 2
- [X] T029 [P] [US2] Contract test for `POST /api/v1/goals` and `GET /api/v1/goals/{goal_id}/gaps` in `masir-api/tests/contract/test_goals_api.py`
- [x] T030 [P] [US2] Hypothesis property-based test for deterministic gap priority formula and prerequisite ordering in `masir-planner/tests/unit/test_gap_priority.py`

### Implementation for User Story 2
- [x] T031 [P] [US2] Create `Skill`, `UserSkill`, and `Goal` SQLAlchemy models with constraints (hours: 2-40, level: 0-4) in `masir-api/src/masir_api/models/skill.py` and `masir-api/src/masir_api/models/goal.py`
- [x] T032 [P] [US2] Create Pydantic v2 schemas for skills, self-assessment "I can…" statements, and goal creation in `masir-api/src/masir_api/schemas/skill.py` and `masir-api/src/masir_api/schemas/goal.py`
- [x] T033 [US2] Implement `SkillTaxonomyService` with autocomplete and ESCO skill graph in `masir-api/src/masir_api/services/skill_service.py`
- [x] T034 [US2] Implement Resana profile skill import service with explicit Grant verification (`GET /platform/v1/grants/check`) in `masir-api/src/masir_api/services/profile_import.py`
- [x] T035 [US2] Implement deterministic gap prioritization engine (`priority = demand × (required - current) × prerequisite_boost`) with human-readable rationale in `masir-planner/src/planner/engine/gap_calculator.py`
- [x] T036 [US2] Implement goal management service with quota enforcement (Free: 1 active, Plus: 3 active) in `masir-api/src/masir_api/services/goal_service.py`
- [x] T037 [US2] Implement FastAPI endpoints for `GET /api/v1/skills`, `POST /api/v1/me/skills`, `POST /api/v1/goals`, and `GET /api/v1/goals/{goal_id}/gaps` in `masir-api/src/masir_api/routes/goals.py`
- [X] T038 [P] [US2] Implement skill autocomplete and 0-4 "I can…" statement assessment UI component in `masir-web/src/components/skills/skill-assessment-card.tsx`
- [X] T039 [P] [US2] Implement goal creation and skill gap dashboard view in `masir-web/src/app/app/goals/[id]/gaps/page.tsx`

**Checkpoint**: User Stories 1 and 2 work independently: skills are assessed, goals created, and deterministic gaps are prioritized.

---

## Phase 5: User Story 3 - Personalized Roadmap Planning Engine (Priority: P1) 🎯 MVP
**Branch:** `feature/roadmap-planner`

**Goal**: Build milestone-based learning roadmaps in prerequisite order with "I can…" outcomes, portfolio practice projects, catalog-only resources, range-based time estimates (never single-point guarantees, max 104 weeks), user editing with prerequisite validation, and version history.

**Independent Test**: Post `/api/v1/roadmaps` with goal ID, verify async generation completes under 30s p95, inspect `/api/v1/roadmaps/{id}` for range estimates (`estimated_weeks_min` to `estimated_weeks_max`), test swapping a milestone to verify prerequisite rejection.

### Tests for User Story 3
- [X] T040 [P] [US3] Contract test for `POST /api/v1/roadmaps` and `GET /api/v1/roadmaps/{roadmap_id}` in `masir-api/tests/contract/test_roadmaps_api.py`
- [X] T041 [P] [US3] Unit test for closed catalog validation (zero fabricated resources, active status check) in `masir-planner/tests/unit/test_catalog_validator.py`
- [X] T042 [P] [US3] Unit test for execution ceiling (plans exceeding 104 weeks return `plan-infeasible`) in `masir-planner/tests/unit/test_plan_ceiling.py`
- [X] T043 [P] [US3] Unit test for prerequisite topological sort and swap validation in `masir-planner/tests/unit/test_topological_sort.py`

### Implementation for User Story 3
- [X] T044 [P] [US3] Create `Roadmap`, `Milestone`, `PracticeProject`, and `ProjectEvidence` SQLAlchemy models in `masir-api/src/masir_api/models/roadmap.py`
- [X] T045 [P] [US3] Create Pydantic v2 schemas for roadmaps, milestones, practice projects, and review versions in `masir-api/src/masir_api/schemas/roadmap.py`
- [X] T046 [US3] Implement topological sorting and prerequisite dependency resolver for skills in `masir-planner/src/planner/engine/prerequisite_resolver.py`
- [X] T047 [US3] Implement deterministic milestone synthesizer and closed catalog resource selector in `masir-planner/src/planner/engine/roadmap_builder.py`
- [X] T048 [US3] Implement range-based completion estimator (calculating min-max week ranges based on capacity) with 104-week ceiling validation in `masir-planner/src/planner/engine/time_estimator.py`
- [X] T049 [US3] Implement graceful non-AI degradation (`mode = simple`) fallback generator in `masir-planner/src/planner/engine/simple_planner.py` per Constitution Principle IV
- [X] T050 [US3] Implement roadmap worker job runner with Valkey background queue and status polling in `masir-planner/src/planner/worker.py`
- [X] T051 [US3] Implement milestone editing service (add, remove, reorder, swap resources with prerequisite validation) in `masir-api/src/masir_api/services/roadmap_service.py`
- [X] T052 [US3] Implement FastAPI endpoints for `POST /api/v1/roadmaps`, `GET /api/v1/roadmaps/{id}`, `GET /api/v1/jobs/{job_id}`, and `PUT /api/v1/roadmaps/{id}/milestones/{milestone_id}` in `masir-api/src/masir_api/routes/roadmaps.py`
- [X] T053 [P] [US3] Implement stepped roadmap visualization component with range estimate banner in `masir-web/src/components/roadmap/stepped-roadmap.tsx`
- [X] T054 [P] [US3] Implement milestone detail view with practice project brief, checklist, and resource cards in `masir-web/src/app/app/milestones/[id]/page.tsx`
- [X] T055 [P] [US3] Implement roadmap version history and comparison view (`what changed`) in `masir-web/src/app/app/roadmaps/[id]/history/page.tsx`

**Checkpoint**: Core MVP planning loop complete! Personalized, range-estimated, prerequisite-validated roadmaps generate reliably without LLM hallucinations.

---

## Phase 6: User Story 4 - Jalali Weekly Planning & Scheduling (Priority: P2)
**Branch:** `feature/jalali-weekly-planner`

**Goal**: Deliver a localized weekly execution experience based on Jalali weeks starting Saturday (`1405-W28`), task check-offs, busy-week capacity adjustment (0%, 25%, 50%), holiday occasion detection (Nowruz, Ramadan), adaptive replanning suggestions, and an iCal calendar feed.

**Independent Test**: Query `/api/v1/weekly-plans/1405/28`, mark a task completed via `/tasks/{id}/complete`, mark a week as busy via `/busy`, and verify honest recalculation of milestone delivery dates.

### Tests for User Story 4
- [X] T056 [P] [US4] Contract test for Jalali weekly plan endpoints in `masir-api/tests/contract/test_weekly_plans_api.py`
- [X] T057 [P] [US4] Unit test for Jalali calendar calculations, Saturday start, and holiday capacity adjustments in `masir-api/tests/unit/test_jalali_calendar.py`
- [X] T058 [P] [US4] Unit test for adaptive replanning trigger (2 consecutive weeks < 50% or 3 hard reflections) in `masir-api/tests/unit/test_adaptive_review.py`

### Implementation for User Story 4
- [X] T059 [P] [US4] Create `WeeklyPlan`, `WeeklyTask`, and `BusyPeriod` SQLAlchemy models in `masir-api/src/masir_api/models/weekly_plan.py`
- [X] T060 [P] [US4] Create Pydantic schemas for weekly plans, task status updates, reflections, and busy periods in `masir-api/src/masir_api/schemas/weekly_plan.py`
- [X] T061 [US4] Implement native Jalali date utility (`jdatetime` wrapper, Saturday-start week notation `YYYY-Www`, Persian holidays) in `masir-api/src/masir_api/utils/jalali.py`
- [X] T062 [US4] Implement `WeeklyPlanningService` for task breakdown (3-6 tasks/week), completion toggles, and carry-over logic in `masir-api/src/masir_api/services/weekly_service.py`
- [X] T063 [US4] Implement busy-week manager with Nowruz/Ramadan/exam occasion detector and schedule shifting in `masir-api/src/masir_api/services/busy_period_service.py`
- [X] T064 [US4] Implement iCal feed generator with rotatable token in `masir-api/src/masir_api/services/ical_service.py`
- [X] T065 [US4] Implement FastAPI endpoints for `GET /api/v1/weekly-plans/{year}/{week}`, `POST /.../tasks/{task_id}/complete`, `POST /.../busy`, and `GET /api/v1/calendar/feed/{token}.ics` in `masir-api/src/masir_api/routes/weekly.py`
- [X] T066 [P] [US4] Implement Jalali weekly task board with task check-off and busy-week toggle in `masir-web/src/app/app/week/page.tsx`
- [X] T067 [P] [US4] Implement week reflection modal ("easy / normal / hard" + notes) in `masir-web/src/components/weekly/week-reflection-modal.tsx`

**Checkpoint**: Jalali weekly planner works with Iranian calendar, Saturday starts, busy periods, and blameless schedule adjustments.

---

## Phase 7: User Story 5 - Resource Catalog & Commercial Neutrality (Priority: P2)
**Branch:** `feature/resource-catalog-neutrality`

**Goal**: Provide a curated catalog of 3,000+ reviewed resources, enforce strict commercial neutrality in ranking (zero affiliate bias verified by counterfactual audits), display Iranian accessibility labels (`direct`, `limited`, `fx_payment`), and handle broken link reporting.

**Independent Test**: Fetch `/api/v1/resources`, verify presence of `access_label`, run counterfactual ranking neutrality audit script to verify affiliate links have zero weight.

### Tests for User Story 5
- [X] T068 [P] [US5] Contract test for resource catalog endpoints in `masir-api/tests/contract/test_catalog_api.py`
- [X] T069 [P] [US5] Automated counterfactual ranking neutrality test verifying affiliate status has 0.0 correlation with ranking order in `masir-planner/tests/unit/test_ranking_neutrality.py` per Constitution Principle I
- [X] T070 [P] [US5] Unit test for broken link reporting threshold (3 user reports triggers replacement) in `masir-planner/tests/unit/test_link_auditor.py`

### Implementation for User Story 5
- [X] T071 [P] [US5] Create `ResourceProvider`, `LearningResource`, `ResourceSkillTag`, and `MilestoneResource` SQLAlchemy models in `masir-api/src/masir_api/models/resource.py`
- [X] T072 [P] [US5] Create Pydantic schemas for resources with accessibility labels and affiliate tags in `masir-api/src/masir_api/schemas/resource.py`
- [X] T073 [US5] Implement neutral resource ranking algorithm (ranked solely on quality, skill relevance, language, format; affiliate weight = 0) in `masir-planner/src/planner/catalog/ranking.py`
- [X] T074 [US5] Implement Iranian accessibility metadata auditor and domestic alternative resolver in `masir-planner/src/planner/catalog/accessibility.py`
- [X] T075 [US5] Implement user resource actions (save, 1-5 rating, broken link report) in `masir-api/src/masir_api/services/resource_service.py`
- [X] T076 [US5] Implement FastAPI endpoints for `GET /api/v1/resources`, `GET /api/v1/resources/{id}`, `POST /api/v1/resources/{id}/report-broken`, and `POST /api/v1/resources/{id}/save` in `masir-api/src/masir_api/routes/resources.py`
- [X] T077 [P] [US5] Implement resource card component with accessibility badges, affiliate disclosure, and swap button in `masir-web/src/components/resources/resource-card.tsx`
- [X] T078 [P] [US5] Implement public methodology disclosure page at `/methodology` explaining ranking neutrality and audit standards in `masir-web/src/app/methodology/page.tsx`
- [X] T079 [US5] Seed baseline catalog with 3,000+ learning resources categorized by Persian/English, accessibility label, and format in `masir-api/scripts/seed_catalog.py`

**Checkpoint**: Catalog delivers neutral, Iran-accessible learning resources with verified transparency and zero hidden commercial ranking bias.

---

## Phase 8: User Story 6 - Job Market Readiness & Next Steps (Priority: P2)
**Branch:** `feature/readiness-assessment`

**Goal**: Calculate user's job market readiness as the mathematical coverage percentage of active market postings without employment promises, track historical readiness, trigger threshold notifications (`masir.goal.readiness_reached`), and provide actionable search links.

**Independent Test**: Query `/api/v1/goals/{id}/readiness`, verify calculation equals `covered_skills / total_essential_skills`, check that description explicitly disclaims employment probability, and verify threshold crossing publishes CloudEvent.

### Tests for User Story 6
- [X] T080 [P] [US6] Contract test for readiness endpoint in `masir-api/tests/contract/test_readiness_api.py`
- [X] T081 [P] [US6] Unit test verifying readiness metric calculation is strictly mathematical coverage with no probability claims in `masir-api/tests/unit/test_readiness_calculator.py` per Constitution Principle I

### Implementation for User Story 6
- [X] T082 [P] [US6] Create Pydantic schemas for readiness report, historical trend, and next step links in `masir-api/src/masir_api/schemas/readiness.py`
- [X] T083 [US6] Implement readiness calculation engine with configurable threshold (default 70%, 50-90% range) in `masir-api/src/masir_api/services/readiness_service.py`
- [X] T084 [US6] Implement threshold crossing event emitter (`masir.goal.readiness_reached`) via Transactional Outbox in `masir-api/src/masir_api/events/readiness_emitter.py`
- [X] T085 [US6] Implement next step recommendation generator (Resana job search link with covered skills pre-filtered) in `masir-api/src/masir_api/services/next_step_service.py`
- [X] T086 [US6] Implement FastAPI endpoint `GET /api/v1/goals/{goal_id}/readiness` in `masir-api/src/masir_api/routes/readiness.py`
- [X] T087 [P] [US6] Implement readiness meter component with statistical sample size and disclaimer banner in `masir-web/src/components/readiness/readiness-gauge.tsx`
- [X] T088 [P] [US6] Implement readiness dashboard page with historical progress graph and next steps in `masir-web/src/app/app/readiness/page.tsx`

**Checkpoint**: Readiness is calculated mathematically, displayed transparently with disclaimers, and events emit reliably upon crossing thresholds.

---

## Phase 9: User Story 7 - Multi-Channel Notifications & Comms Integration (Priority: P3)
**Branch:** `feature/notification-system`

**Goal**: Deliver scheduled weekly plans (Saturday 8:00), midweek nudges (Tuesday 19:00), and weekly summaries (Friday 20:00) via Core `comms` (Bale, Telegram, Email, SMS) with quiet hours enforcement and anti-spam backoff.

**Independent Test**: Trigger test notification via `/api/v1/admin/nudge-tick`, verify quiet hours suppression between 22:30 and 7:30, and verify anti-spam backoff after 3 unresponded weeks.

### Tests for User Story 7
- [x] T089 [P] [US7] Unit test for quiet hours check (22:30 to 7:30) and timezone conversion in `masir-api/tests/unit/test_quiet_hours.py`
- [x] T090 [P] [US7] Unit test for anti-spam exponential backoff and monthly check-in transition in `masir-api/tests/unit/test_anti_spam.py`

### Implementation for User Story 7
- [x] T091 [P] [US7] Create `NotificationTemplate`, `UserNotification`, and `AntiSpamTracker` SQLAlchemy models in `masir-api/src/masir_api/models/notification.py`
- [x] T092 [US7] Implement Core `comms` client (`POST /platform/v1/notifications`) with Bale, Telegram, SMS, and Email channel fallbacks in `masir-api/src/masir_api/integrations/comms_client.py`
- [x] T093 [US7] Implement nudge scheduler worker checking Valkey scheduled tasks, timezone offsets, and quiet hours in `masir-api/src/masir_api/workers/nudge_worker.py`
- [x] T094 [US7] Implement anti-spam tracker with 3-week unresponded suppression and 1-click pause in `masir-api/src/masir_api/services/anti_spam_service.py`
- [x] T095 [US7] Implement notification settings endpoints `GET/PUT /api/v1/me/settings/notifications` in `masir-api/src/masir_api/routes/settings.py`
- [x] T096 [P] [US7] Implement notification preferences management UI in `masir-web/src/app/app/settings/notifications/page.tsx`

**Checkpoint**: Multi-channel notifications deliver respectfully, on time, without blame, adhering strictly to quiet hours and anti-spam limits.

---

## Phase 10: User Story 8 - MCP Server for External AI Integration (Priority: P3)
**Branch:** `feature/mcp-server`

**Goal**: Provide a Model Context Protocol (MCP) streamable HTTP server on `/mcp` exposing the 5 README tools (`search_roles`, `analyze_skill_gaps`, `generate_learning_plan`, `check_resource_accessibility`, `track_progress`).

**Independent Test**: Connect to `/mcp` via SSE client, list tools to verify all 5 tools are exposed, call `search_roles` and verify structured text response with market context.

### Tests for User Story 8
- [X] T097 [P] [US8] [BACKEND] Integration test for MCP tool discovery and execution via SSE in `masir-api/tests/integration/test_mcp_server.py`
- [X] T098 [P] [US8] [BACKEND] Unit test verifying MCP tool outputs contain no employment promises or single-point time estimates in `masir-api/tests/unit/test_mcp_honest_outputs.py`

### Implementation for User Story 8
- [X] T099 [P] [US8] [BACKEND] Setup MCP protocol handler with SSE transport and tool registry in `masir-api/src/masir_api/mcp/server.py`
- [X] T100 [P] [US8] [BACKEND] Implement `search_roles` MCP tool in `masir-api/src/masir_api/mcp/tools/search_roles.py`
- [X] T101 [P] [US8] [BACKEND] Implement `analyze_skill_gaps` MCP tool in `masir-api/src/masir_api/mcp/tools/analyze_gaps.py`
- [X] T102 [P] [US8] [BACKEND] Implement `generate_learning_plan` MCP tool in `masir-api/src/masir_api/mcp/tools/generate_plan.py`
- [X] T103 [P] [US8] [BACKEND] Implement `check_resource_accessibility` MCP tool in `masir-api/src/masir_api/mcp/tools/check_accessibility.py`
- [X] T104 [P] [US8] [BACKEND] Implement `track_progress` MCP tool in `masir-api/src/masir_api/mcp/tools/track_progress.py`
- [X] T105 [US8] [BACKEND] Mount MCP router under `/mcp` with Bearer auth in `masir-api/src/masir_api/main.py`

**Checkpoint**: MCP server allows external AI agents to access Masir career pathing tools safely and deterministically.

---

## Phase 11: User Story 9 - Privacy, Data Sovereignty & 72-Hour Purge (Priority: P3)
**Branch:** `feature/privacy-data-sovereignty`

**Goal**: Guarantee user sovereignty over sensitive career intentions with OAuth Grant revocation handling, complete data export (`GET /v1/me/export`), and complete 72-hour account deletion (`DELETE /v1/me`) across PostgreSQL, Valkey, and Outbox archives.

**Independent Test**: Issue `DELETE /api/v1/me`, verify 72-hour purge schedule is created, verify imported profile data purge choice works on Grant revocation.

### Tests for User Story 9
- [x] T106 [P] [US9] Integration test for complete data export generation in `masir-api/tests/integration/test_data_export.py`
- [x] T107 [P] [US9] Integration test for 72-hour purge pipeline across all database tables and Valkey keys in `masir-api/tests/integration/test_data_purge.py` per Constitution Principle II

### Implementation for User Story 9
- [x] T108 [P] [US9] Implement PostgreSQL Row-Level Security (RLS) policies for user data isolation in `masir-api/alembic/versions/add_rls_policies.py`
- [x] T109 [US9] Implement full user data exporter generating normalized JSON archive in `masir-api/src/masir_api/services/export_service.py`
- [x] T110 [US9] Implement 72-hour account purge coordinator with Valkey key cleanup and DB deletion in `masir-api/src/masir_api/services/purge_service.py`
- [x] T111 [US9] Implement Grant revocation webhook consumer (`masir.grant.revoked`) offering data retention choice in `masir-api/src/masir_api/events/grant_revocation_consumer.py`
- [x] T112 [US9] Implement FastAPI endpoints for `GET /api/v1/me/export` and `DELETE /api/v1/me` in `masir-api/src/masir_api/routes/privacy.py`
- [x] T113 [P] [US9] Implement data export and account deletion privacy settings UI in `masir-web/src/app/app/settings/data/page.tsx`

**Checkpoint**: Privacy and data sovereignty contracts are fully enforced with automated 72-hour SLAs.

---

## Phase 12: Polish & Cross-Cutting Concerns
**Branch:** `phase/polish-quality`

**Purpose**: Offline PWA caching, E2E validation, a11y testing, container deployment hardening, and quickstart verification

- [x] T114 [P] Implement PWA Service Worker with offline caching for current weekly plan in `masir-web/public/sw.js` and `masir-web/src/lib/pwa.ts`
- [x] T115 [P] Setup Playwright bilingual (Persian RTL / English LTR) E2E test suite in `masir-web/tests/e2e/user-journey.spec.ts`
- [x] T116 [P] Setup automated `@axe-core/playwright` accessibility audit (WCAG 2.2 AA compliance) in `masir-web/tests/e2e/accessibility.spec.ts`
- [x] T117 [P] Implement Helm chart configurations with NetworkPolicies, triple probes, and read-only root filesystems in `infrastructure/helm/masir/`
- [x] T118 Run complete quickstart validation scenarios 1 through 6 per `specs/001-masir-mvp/quickstart.md`
- [x] T119 [P] Update API documentation and OpenAPI schemas in `docs/api/openapi.json`

---

## Phase 13: Subscription Tiers, Quota Enforcement & Downgrade Engine (Priority: P2)
**Branch:** `feature/subscription-quotas`

**Goal**: Implement strict quota and limit enforcement across Free, Masir Plus, and Organizational tiers, including sliding-window Valkey counters, downgrade reconciliation (never deleting data), MCP quota deduction, and checkout integration.

**Independent Test**: Create active goals up to tier limit (1 for Free, 3 for Plus) and verify rejection on exceeding; call roadmap review endpoint >2 times/month on Free tier and verify 429 quota response; trigger simulated downgrade and verify extra goals transition to `paused` state while preserving roadmap projects.

### Tests for Quota & Tier System
- [X] T120 [P] [QUOTA] [BACKEND] Unit tests for `QuotaService` sliding-window counter and monthly reset logic in `masir-api/tests/unit/test_quota_service.py`
- [X] T121 [P] [QUOTA] [BACKEND] Integration test for plan downgrade reconciliation (pausing excess goals, preserving projects) in `masir-api/tests/integration/test_downgrade_reconciliation.py`

### Implementation for Quota & Tier System
- [X] T122 [P] [QUOTA] [BACKEND] Create `SubscriptionTier`, `UserSubscription`, and `UserQuotaUsage` SQLAlchemy models in `masir-api/src/masir_api/models/subscription.py`
- [X] T123 [P] [QUOTA] [BACKEND] Create Pydantic v2 schemas for tiers, quota consumption, and checkout sessions in `masir-api/src/masir_api/schemas/subscription.py`
- [X] T124 [QUOTA] [BACKEND] Implement `QuotaService` with Valkey sliding window counters (`masir:quota:{user_id}:{metric}:{period}`) enforcing monthly limits (reviews, suggestions, SMS, saves, project options) in `masir-api/src/masir_api/services/quota_service.py`
- [X] T125 [QUOTA] [BACKEND] Implement plan downgrade reconciliation service in `masir-api/src/masir_api/services/downgrade_service.py` (pauses goals exceeding 1, reverts market views to summary, preserves existing roadmap projects)
- [X] T126 [QUOTA] [BACKEND] Implement MCP tool quota interceptor to validate and deduct user quota for all 5 streaming tools in `masir-api/src/masir_api/mcp/quota_interceptor.py`
- [X] T127 [QUOTA] [BACKEND] Implement checkout session endpoint `POST /api/v1/checkout-sessions` and subscription status `GET /api/v1/me/subscription` in `masir-api/src/masir_api/routes/subscription.py`
- [X] T128 [P] [QUOTA] [FRONTEND] Implement `/plus` plans and payment page with tier comparison matrix (Free, Plus, Org) and Toman pricing in `masir-web/src/app/plus/page.tsx`

---

## Phase 14: Core User Application Routes & Onboarding (Priority: P2)
**Branch:** `feature/core-user-routes`

**Goal**: Deliver complete user-facing application routes specified in the application surface matrix: onboarding wizard, root dashboard, goal details and market slices, interactive roadmap, week planner routes, skills portal, resources catalog, and settings hubs.

**Independent Test**: Complete onboarding wizard at `/start`, load authenticated `/app` dashboard, navigate to `/app/goals/[id]` and `/app/goals/[id]/market`, view stepped roadmap at `/app/roadmaps/[id]`, navigate specific Jalali week at `/app/week/1405-W28`, and manage connections at `/app/settings/connections`.

### Implementation for Core User Routes
- [X] T129 [P] [ROUTES] [FRONTEND] Implement 3-step onboarding wizard `/start` (goal selection, skill self-assessment, weekly hours 2-40h) in `masir-web/src/app/start/page.tsx`
- [X] T130 [P] [ROUTES] [FRONTEND] Implement authenticated root dashboard `/app` showing active Jalali week card, active milestone progress, and readiness gauge in `masir-web/src/app/app/page.tsx`
- [X] T131 [P] [ROUTES] [FRONTEND] Implement goal overview page `/app/goals/[id]` with goal status, essential skills coverage, and tab navigation in `masir-web/src/app/app/goals/[id]/page.tsx`
- [X] T132 [P] [ROUTES] [FRONTEND] Implement goal market view `/app/goals/[id]/market` with nationwide summary (Free) vs city/remote 12-month trends (Plus gated) in `masir-web/src/app/app/goals/[id]/market/page.tsx`
- [X] T133 [P] [ROUTES] [FRONTEND] Implement interactive stepped roadmap page `/app/roadmaps/[id]` rendering `SteppedRoadmap` with milestone dependency editor in `masir-web/src/app/app/roadmaps/[id]/page.tsx`
- [X] T134 [P] [ROUTES] [FRONTEND] Implement dynamic Jalali week plan route `/app/week/[week]` with parameter parsing (e.g., `1405-W28`) in `masir-web/src/app/app/week/[week]/page.tsx`
- [X] T135 [P] [ROUTES] [FRONTEND] Implement user skills inventory and self-assessment portal `/app/skills` with ESCO search in `masir-web/src/app/app/skills/page.tsx`
- [X] T136 [P] [ROUTES] [FRONTEND] Implement resource catalog and bookmarks page `/app/resources` with 50/500 save quota enforcement and Iran access filters in `masir-web/src/app/app/resources/page.tsx`
- [X] T137 [P] [ROUTES] [FRONTEND] Implement public learning resource detail page `/resources/[id]` with Iran access badge, pricing, and report broken link modal in `masir-web/src/app/resources/[id]/page.tsx`
- [X] T138 [P] [ROUTES] [FRONTEND] Implement settings hub `/app/settings` with navigation to notifications, connections, data sovereignty, and subscription in `masir-web/src/app/app/settings/page.tsx`
- [X] T139 [P] [ROUTES] [FRONTEND] Implement OAuth Grants and external connections page `/app/settings/connections` (`profile_read`, `jooya_share`, `org_share`) in `masir-web/src/app/app/settings/connections/page.tsx`

---

## Phase 15: Public Role Discovery & Exploration (Priority: P2)
**Branch:** `feature/public-roles-directory`

**Goal**: Complete public role catalog and public SEO pages specified in Section 3 Routes matrix with market demand summaries, sample size disclosures (<30), and category exploration.

**Independent Test**: Browse `/roles` with level and keyword filters, click through to `/roles/[slug]`, verify JSON-LD structured data and statistical disclosure badges.

### Implementation for Public Role Exploration
- [X] T140 [P] [ROUTES] [FRONTEND] Implement public role discovery search page `/roles` with Persian/Finglish normalizer, level filters, and active posting counts in `masir-web/src/app/roles/page.tsx`
- [X] T141 [P] [ROUTES] [FRONTEND] Implement public role detail page `/roles/[slug]` with SEO metadata, ESCO skill tree, market demand chart, and <30 sample size disclosure badge in `masir-web/src/app/roles/[slug]/page.tsx`
- [X] T142 [ROUTES] [BACKEND] Implement seed script for 30 high-demand roles with ESCO skill requirements and market demand snapshots in `masir-api/scripts/seed_roles.py`

---

## Phase 16: Post-MVP & Organizational Extensions (Priority: P3)
**Branch:** `feature/org-operator-extensions`

**Goal**: Deliver organizational program participation (`/join/[code]`), enterprise counselor dashboard with 10-person k-anonymity privacy (`/org`, `/org/cohorts/[id]`), and operator content moderation tools (`/ops/*`).

**Independent Test**: Register cohort invite code via `/join/[code]`, access aggregate counselor dashboard with mock cohort >10 members, and review content moderation queue on `/ops/audits`.

### Implementation for Post-MVP & Organizational Extensions
- [X] T143 [P] [ORG] [FRONTEND] Implement cohort invitation acceptance page `/join/[code]` validating program code and enrolling learner in `masir-web/src/app/join/[code]/page.tsx`
- [X] T144 [P] [ORG] [FRONTEND] Implement organization aggregate dashboard `/org` and cohort view `/org/cohorts/[id]` with 10-person k-anonymity privacy in `masir-web/src/app/org/page.tsx` and `masir-web/src/app/org/cohorts/[id]/page.tsx`
- [X] T145 [P] [OPS] [FRONTEND] Implement content operator review tools `/ops/catalog`, `/ops/roles`, `/ops/providers`, `/ops/audits` in `masir-web/src/app/ops/page.tsx`
- [X] T146 [ORG] [BACKEND] Implement organizational cohort management and aggregate reporting endpoints `GET /api/v1/org/cohorts/{id}/analytics` enforcing 10-person threshold in `masir-api/src/masir_api/routes/org.py`
- [X] T147 [OPS] [BACKEND] Implement operator catalog moderation endpoints for reviewing broken links and counterfactual audit logs in `masir-api/src/masir_api/routes/ops.py`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately.
- **Foundational (Phase 2)**: Depends on Setup completion — **BLOCKS all user stories**.
- **User Stories (Phase 3+)**: All depend on Foundational phase completion.
  - **US1 (Role Discovery)**: Can start immediately after Foundational.
  - **US2 (Skills Assessment)**: Can start after Foundational; integrates with US1 for role context.
  - **US3 (Roadmap Planning)**: Depends on US1 and US2 (needs roles, skills, and gaps).
  - **US4 (Weekly Planning)**: Depends on US3 (needs roadmap milestones).
  - **US5 (Resource Catalog)**: Can proceed in parallel with US1-US4; required for milestone resource assignments in US3.
  - **US6 (Readiness)**: Depends on US2 and US3.
  - **US7 (Notifications)**: Depends on US4 (weekly plan triggers).
  - **US8 (MCP Server)**: Depends on US1, US2, US3, US5, US6 services.
  - **US9 (Privacy & Purge)**: Can proceed in parallel after Foundational.
- **Polish (Final Phase)**: Depends on all user story implementations.

### User Story Execution Path

```text
Phase 1: Setup
    │
    ▼
Phase 2: Foundational (Blocking)
    │
    ├─────────────────────────────┬──────────────────────────┐
    ▼                             ▼                          ▼
Phase 3: US1 (Roles & Market)  Phase 7: US5 (Catalog)    Phase 11: US9 (Privacy)
    │                             │
    ▼                             │
Phase 4: US2 (Skills & Gaps)      │
    │                             │
    ├─────────────────────────────┘
    ▼
Phase 5: US3 (Roadmap Planner) ──► 🎯 MVP MILESTONE!
    │
    ├─────────────────────────────┐
    ▼                             ▼
Phase 6: US4 (Weekly Plan)     Phase 8: US6 (Readiness)
    │                             │
    ▼                             ▼
Phase 9: US7 (Notifications)   Phase 10: US8 (MCP Server)
    │                             │
    └─────────────────────────────┘
    │
    ▼
Phase 12: Polish, PWA, A11y & E2E Validation
    │
    ├─────────────────────────────┬──────────────────────────┐
    ▼                             ▼                          ▼
Phase 13: Subscription Quotas  Phase 14: Core User Routes Phase 15: Public Roles Directory
    │                             │                          │
    └─────────────────────────────┴──────────────────────────┘
                                  │
                                  ▼
                    Phase 16: Org & Operator Extensions
```

---

## Parallel Opportunities

- **Setup (Phase 1)**: All tasks `T002`, `T003`, `T004`, `T005`, `T006` can run concurrently once `T001` creates the repo structure.
- **Foundational (Phase 2)**: Database models (`T007`, `T008`), middlewares (`T009`, `T010`), auth (`T011`), outbox (`T012`, `T013`), and frontend theme tokens (`T014`, `T015`) can run in parallel.
- **US1**: Backend models/schemas (`T019`, `T020`) and Frontend pages (`T026`, `T027`) can proceed in parallel.
- **US3**: Topological resolver (`T046`), closed catalog validator (`T047`), time estimator (`T048`), and UI roadmap components (`T053`, `T054`) can be written simultaneously by multiple developers.
- **US5 (Catalog)** can be developed completely in parallel with US1-US4.
- **Phase 13 (Quotas)**: Models (`T122`), schemas (`T123`), and pricing page (`T128`) can be implemented concurrently.
- **Phase 14 (Core User Routes)**: Each page route (`T129` through `T139`) operates on separate route directories and can run in parallel.
- **Phase 15 (Public Roles Directory)**: Public discovery `/roles` (`T140`) and public detail `/roles/[slug]` (`T141`) can proceed in parallel.

---

## Implementation Strategy

### MVP First (Phases 1 through 5: US1, US2, US3)

1. Complete **Phase 1: Setup** & **Phase 2: Foundational** (establishes DB, Auth, Theme, Outbox).
2. Implement **User Story 1** (Role search, market demand view, public role page).
3. Implement **User Story 2** (Skill assessment with "I can…" statements, deterministic gap prioritization).
4. Implement **User Story 3** (Topological roadmap builder, closed catalog validator, range-based estimator).
5. **STOP and VALIDATE**: Test complete MVP flow end-to-end (Goal → Gaps → Range-based Roadmap) without any external LLM dependencies!

### Incremental Delivery (Phases 6 through 16)

6. Deliver **US4: Jalali Weekly Planning** (Saturday cycles, busy weeks, reflections).
7. Deliver **US5: Catalog & Commercial Neutrality** (access labels, counterfactual audits).
8. Deliver **US6: Readiness Assessment** (coverage percentage, threshold events).
9. Deliver **US7: Multi-Channel Notifications** (Bale/Telegram/Email, quiet hours).
10. Deliver **US8: MCP Server** (5 streaming tools).
11. Deliver **US9: Privacy & 72-Hour Purge** (RLS, export, deletion).
12. Finalize **Phase 12: Polish & Quality** (PWA offline caching, Playwright E2E suites, WCAG AA audits).
13. Deliver **Phase 13: Subscription Tiers & Quota Enforcement** (Valkey sliding-window counters, downgrade reconciliation, `/plus` checkout).
14. Deliver **Phase 14: Core User Application Routes** (`/start`, `/app`, `/app/goals/[id]`, `/app/goals/[id]/market`, `/app/roadmaps/[id]`, `/app/week/[week]`, `/app/skills`, `/app/resources`, `/resources/[id]`, `/app/settings`, `/app/settings/connections`).
15. Deliver **Phase 15: Public Role Explorer & SEO Directory** (`/roles`, `/roles/[slug]`, role seed script).
16. Deliver **Phase 16: Post-MVP & Organizational Extensions** (`/join/[code]`, `/org`, `/org/cohorts/[id]`, `/ops/*`).
