# Implementation Plan: Masir MVP - Career Path Planning Platform

**Branch**: `001-masir-mvp` | **Date**: 2026-10-05 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-masir-mvp/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Masir MVP implements a career path planning platform that bridges the gap between Iranian job market requirements and personalized learning roadmaps. The system provides honest, data-driven career guidance without employment guarantees, using real market demand from Resana postings to generate personalized learning plans with Persian-first accessibility and offline resilience.

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: Python 3.14 (backend), TypeScript 7 (frontend)

**Primary Dependencies**: FastAPI 0.142, Pydantic 2.13, SQLAlchemy 2.1 (async), Next.js 16, React 19, Tailwind CSS 4

**Storage**: PostgreSQL 18 with CloudNativePG, Valkey 9 for caching/locks, Kafka/Redpanda for events

**Testing**: pytest + Hypothesis (Python), Vitest + Testing Library (TypeScript), Playwright (E2E)

**Target Platform**: Kubernetes 1.37 clusters, web browsers (PWA), mobile-responsive

**Project Type**: Multi-service web platform (masir-web, masir-api, masir-planner, masir-catalog, masir-nudges)

**Performance Goals**: API p95 ≤ 200ms, roadmap generation ≤ 30s p95, PWA offline capability

**Constraints**: Iran-accessible resources only, Persian-first UI, no employment guarantees, commercial neutrality

**Scale/Scope**: 10k+ concurrent users, 30+ role templates, 3000+ learning resources, Jalali calendar support

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Core Principle Compliance

**✓ I. Honest Career Guidance & Market Truth**: 
- All estimates are ranges (never single-point promises)
- Readiness = mathematical coverage percentage (not employment probability)
- Market statistics include sample size, region, data source, observation window
- Commercial neutrality enforced (no paid placement in rankings)

**✓ II. Privacy, Consent & User Sovereignty**:
- Zero cross-exposure to employers or public profiles without grants
- OAuth Grant system for Resana profile integration
- 72-hour data export/purge SLA
- Row-level security with tenant_id isolation

**✓ III. Iran-First Accessibility, Offline Resilience & Universal Design**:
- Jalali calendar with Saturday week start (1405-W28 format)
- Local fonts only (Vazirmatn, Sora, IRANYekan) - no external CDNs
- Resource accessibility audits from within Iran (direct/limited/fx_payment)
- Three-theme system (day/night/dark-blue) with RTL-first layout
- PWA with offline weekly plan caching

**✓ IV. Deterministic Core Planning with Governed AI Assistance**:
- Deterministic skill topology and gap prioritization algorithm
- LLM constrained to synthesis only within JSON Schema bounds
- Closed catalog validation (no fabricated resources)
- Graceful degradation to simple mode when AI unavailable

**✓ V. Comprehensive Quality Gates, Contract Testing & AI Evals**:
- Python coverage ≥ 85%, TypeScript ≥ 80%
- Contract testing with Schemathesis and oasdiff
- E2E testing with Playwright (Persian/English, desktop/mobile)
- Golden AI evaluations for all prompt versions

### Architecture Standards Compliance

**✓ Technology Stack**: Python 3.14 + FastAPI (backend), Next.js 16 + React 19 (frontend)
**✓ Container Security**: Multi-stage builds, non-root user (UID 10001), read-only filesystem
**✓ Kubernetes Deployment**: 1.37 with Pod Security Standards restricted mode
**✓ Database Isolation**: Dedicated PostgreSQL schemas (api, planner, catalog)
**✓ Transactional Outbox**: CloudEvents via Kafka with idempotent consumers

**GATE STATUS: PASSED** - All constitutional requirements satisfied by design.

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# Masir Multi-Service Architecture
masir-web/                    # Next.js 16 Frontend (PWA)
├── src/
│   ├── app/                  # App Router pages
│   │   ├── (auth)/          # Auth-required routes
│   │   ├── roles/           # Public role pages
│   │   └── api/             # API route handlers
│   ├── components/          # React components
│   │   ├── ui/              # Design system components
│   │   ├── forms/           # Form components
│   │   └── charts/          # Data visualization
│   ├── lib/                 # Utilities and config
│   ├── hooks/               # Custom React hooks
│   └── types/               # TypeScript definitions
├── public/
│   ├── fonts/               # Local font assets
│   └── icons/               # PWA icons
└── tests/
    ├── e2e/                 # Playwright tests
    └── unit/                # Vitest tests

masir-api/                   # FastAPI Backend
├── src/
│   ├── masir_api/
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── routes/          # FastAPI routers
│   │   ├── services/        # Business logic
│   │   ├── middleware/      # Auth, CORS, etc.
│   │   └── mcp/             # MCP server endpoints
│   └── alembic/             # Database migrations
├── tests/
│   ├── unit/                # pytest unit tests
│   ├── integration/         # Database integration
│   └── contract/            # API contract tests
└── scripts/                 # Deployment scripts

masir-planner/               # Planning Engine Worker
├── src/
│   ├── planner/
│   │   ├── engine/          # Core planning algorithms
│   │   ├── market/          # Demand aggregation
│   │   ├── catalog/         # Resource management
│   │   └── events/          # Event handlers
│   └── prompts/             # LLM prompt templates
└── tests/
    ├── unit/                # Algorithm tests
    └── integration/         # End-to-end planning

shared/                      # Shared libraries
├── events/                  # CloudEvents schemas
├── auth/                    # OAuth Grant utilities
└── config/                  # Environment config

infrastructure/              # Deployment configs
├── kubernetes/              # K8s manifests
├── helm/                    # Helm charts
└── docker/                  # Dockerfiles

docs/                        # Documentation
├── rules/                   # Engineering standards
├── api/                     # OpenAPI specs
└── deployment/              # Deployment guides
```

**Structure Decision**: Multi-service monorepo architecture selected to enable:
1. Independent scaling of planning engine vs. API
2. Clear separation between deterministic core (planner) and UI/API layers
3. Shared event schemas and authentication utilities
4. Unified deployment and testing workflows

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |

## Constitution Check (Post-Design)

*Re-evaluation after Phase 1 design completion.*

### Updated Compliance Review

**✓ I. Honest Career Guidance & Market Truth**: 
- ✅ API contracts enforce range estimates (min_weeks/max_weeks)
- ✅ Readiness clearly documented as "percentage coverage, not employment probability"
- ✅ All market data includes required metadata (sample_size, observation_window, data_source)
- ✅ MCP tools explicitly avoid employment guarantees in response formats
- ✅ Commercial neutrality enforced through resource ranking algorithms

**✓ II. Privacy, Consent & User Sovereignty**:
- ✅ Data model implements Grant-based permissions with revocation
- ✅ 72-hour export/deletion endpoints defined in REST API
- ✅ Row-level security specified for organizational data isolation
- ✅ No cross-exposure mechanisms in user profile or progress tracking

**✓ III. Iran-First Accessibility, Offline Resilience & Universal Design**:
- ✅ Jalali calendar integrated into weekly planning (1405-W28 format)
- ✅ Resource accessibility checking implemented in MCP tools
- ✅ PWA offline caching specified in quickstart validation
- ✅ Three-theme system validated in test scenarios
- ✅ RTL layout testing included in validation guide

**✓ IV. Deterministic Core Planning with Governed AI Assistance**:
- ✅ Gap prioritization algorithm documented as deterministic
- ✅ LLM degradation to template-based planning specified
- ✅ Resource catalog validation prevents fabricated recommendations
- ✅ Planning engine architecture separates deterministic core from AI synthesis

**✓ V. Comprehensive Quality Gates, Contract Testing & AI Evals**:
- ✅ OpenAPI contracts defined for all endpoints
- ✅ Multi-tier testing strategy documented in quickstart
- ✅ Performance targets specified (API < 200ms p95, roadmap < 30s p95)
- ✅ Error scenarios and rate limiting validation included

### Architecture Compliance Verification

**✅ Multi-Service Architecture**: Properly separated concerns (web/api/planner/catalog/nudges)
**✅ Database Isolation**: Dedicated schemas with RLS for tenant separation
**✅ Event-Driven Integration**: Transactional outbox pattern with CloudEvents
**✅ Container Security**: Non-root users and read-only filesystems specified
**✅ API Standards**: RFC 9457 error handling and idempotency keys implemented

**FINAL GATE STATUS: PASSED** - All constitutional requirements satisfied in detailed design.

---

## Detailed Routes & Application Surface

### 1. Public & Marketing Routes
- `/` — Landing page with hero, value proposition, and role search box.
- `/roles` — Public role explorer with search autocomplete, level filters (intern, junior, mid, senior), and demand counts.
- `/roles/[slug]` — Public role details with SEO metadata, ESCO skill mappings, market demand breakdown, and sample size disclosure (<30 sample warnings).
- `/methodology` — Public methodology disclosure explaining commercial neutrality, 0.0 affiliate weight, counterfactual audits, and Iran access classifications.
- `/plus` — Subscription tier comparison (Free vs. Masir Plus vs. Organizational), feature matrix, pricing in Toman, and checkout session launcher (`POST /api/v1/checkout-sessions`).

### 2. User Onboarding & Core Application Routes
- `/start` — 3-step onboarding wizard: career goal selection, initial skills self-assessment ("I can..." statements), and weekly study hours constraint (2–40 hrs).
- `/app` — Primary authenticated dashboard: current Jalali week progress bar, active milestone overview, career readiness gauge, and quick action shortcuts.
- `/app/goals/[id]` — Career goal detail view showing target role, essential skills coverage, and tabs for gaps and market analytics.
- `/app/goals/[id]/gaps` — Prioritized skill gaps computed deterministically (`priority = demand × (required − current) × prerequisite_boost`).
- `/app/goals/[id]/market` — Goal-specific labor market view comparing nationwide summary (Free) vs. city, remote, and 12-month trends (Plus).
- `/app/roadmaps/[id]` — Interactive stepped roadmap visualization with range-based estimates (min–max weeks) and milestone dependency editing.
- `/app/roadmaps/[id]/history` — Version comparison history ("what changed" between reviews and replanning runs).
- `/app/milestones/[id]` — Detailed milestone view with practice project briefs, checklist criteria, learning resources, and portfolio evidence upload.
- `/app/week` & `/app/week/[week]` — Jalali weekly board (Saturday–Friday) supporting specific week codes (e.g., `1405-W28`), task status toggling, busy-period adjustments, and iCal feed synchronization.
- `/app/skills` — Comprehensive skill inventory and self-assessment portal with ESCO taxonomy search and verified badge display.
- `/app/resources` — Learning resources catalog with filters for Iran accessibility (`direct`, `limited`, `fx_payment`), language, format, and personal saved resources list.
- `/resources/[id]` — Public resource detail page showing access status, pricing (Free/Toman/USD), community rating, and broken link reporting.
- `/app/readiness` — Career readiness gauge showing mathematical job posting coverage percentage, disclaimer banner, and historical trend chart.
- `/app/settings` — Account settings hub with navigation to notifications, connections, data sovereignty, and subscription management.
- `/app/settings/notifications` — Communication channels (Bale, Telegram, Email, SMS), scheduled weekly nudges, and quiet hours configuration.
- `/app/settings/connections` — OAuth Grants management (`profile_read`, `jooya_share`, `org_share`) and external application permissions.
- `/app/settings/data` — Data sovereignty portal featuring complete JSON archive download (`GET /api/v1/me/export`) and 72-hour irreversible deletion requests (`DELETE /api/v1/me`).

### 3. Post-MVP & Organizational Extensions
- `/join/[code]` — Organizational cohort invite code validation and program goal assignment.
- `/org` & `/org/cohorts/[id]` — Enterprise aggregate dashboard for university counselors/managers with 10-person k-anonymity privacy protection.
- `/ops/catalog`, `/ops/roles`, `/ops/providers`, `/ops/audits` — Content operator portal for reviewing user-submitted resources, broken link reports, and weekly counterfactual audit logs.

---

## Quotas, Entitlements & Plan Downgrade Engine

### 1. Entitlement Matrix
| Quota Metric | Free Tier | Masir Plus | Organizational Package |
|---|---|---|---|
| **Active Goals** | 1 | 3 | 1 individual + 1 program goal |
| **Roadmap Reviews** | 2 / month | Unlimited (fair use: 30/mo) | Like Plus |
| **Role Suggestions** | 5 / month | 30 / month | Like Plus |
| **Market Analytics** | Nationwide summary | City, remote, 12-mo trend | Like Plus |
| **Milestone Project Options** | 1 option | 3 options | 3 options |
| **Resource Bookmarks** | 50 saves | 500 saves | 500 saves |
| **Reminder SMS** | 4 / month | 12 / month | 4 / month |
| **Calendar Feeds** | ✓ Included | ✓ Included | ✓ Included |
| **AI README Feedback** | — | 10 / month (Post-MVP) | 10 / month |
| **Program Cohort Capacity**| — | — | 500 members, 20 groups, 10 counselors |

### 2. Quota Tracking Architecture
- **Storage**: Redis/Valkey sliding window counters (`masir:quota:{user_id}:{metric}:{period}`) backed by PostgreSQL `UserQuotaUsage` table.
- **MCP Tool Interceptor**: MCP streaming tools (`search_roles`, `analyze_skill_gaps`, `generate_learning_plan`, etc.) consume from the exact same user quotas via middleware validation.
- **Graceful Downgrade Policy**:
  - Expiration of Plus plan **never deletes data**.
  - If active goals > 1, extra goals are paused; user prompted to select which single goal remains active.
  - Market analytics slices revert to nationwide summary view.
  - Previously selected projects on active roadmaps remain intact.

