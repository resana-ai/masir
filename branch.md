# Masir (مسیر) - Development Branches by Implementation Phase

This document outlines the Git branch structure aligned with the implementation phases defined in `specs/001-masir-mvp/tasks.md`.

## Implementation Strategy

Each phase corresponds to a dedicated feature branch that can be developed independently after its prerequisites are met. This enables parallel development while maintaining clear dependency ordering.

## Branch Structure by Phase

### Phase 1: Setup (Shared Infrastructure)
**Branch:** `phase/setup-infrastructure`
- Repository structure and monorepo configuration
- Python 3.14 + FastAPI and Next.js 16 + React 19 environment setup
- Local fonts configuration (zero CDN dependencies)
- Docker multi-stage builds with unprivileged execution
- PostgreSQL 18, Valkey 9, and Redpanda Kafka via Docker Compose

### Phase 2: Foundational (Blocking Prerequisites)
**Branch:** `phase/foundational-core`
- PostgreSQL async sessions with schema isolation (`api`, `planner`, `catalog`)
- Alembic migrations with multi-schema support
- RFC 9457 Problem Details error handling
- Valkey distributed locks and idempotency middleware
- OAuth Grant verification and bearer token auth
- Transactional Outbox pattern with CloudEvents to Kafka
- Design system CSS tokens (3 themes: day/night/dark-blue)
- Theme switcher and RTL/LTR locale detection

**⚠️ CRITICAL BLOCKER**: All user story phases depend on this completion.

---

## MVP User Story Phases (P1 Priority)

### Phase 3: Role Discovery & Market Demand View
**Branch:** `feature/role-discovery-market`
- Persian/English/Finglish role search with normalization
- Market demand analysis with statistical transparency
- Sample size disclosure (<30 postings rule)
- Public SEO role pages with demand charts
- 3 closest role suggestions based on skills

### Phase 4: Skills Assessment & Gap Analysis  
**Branch:** `feature/skills-gap-analysis`
- Skill taxonomy autocomplete and "I can..." self-assessment (0-4 levels)
- Resana profile import with OAuth Grant verification
- Deterministic gap prioritization (`priority = demand × (required - current) × prerequisite_boost`)
- Goal creation with quota enforcement (Free: 1, Plus: 3)
- Essential vs bonus skills classification

### Phase 5: Personalized Roadmap Planning Engine
**Branch:** `feature/roadmap-planner`
- Milestone-based roadmaps with prerequisite ordering
- Range-based time estimates (never single-point guarantees)
- Closed catalog resource validation (zero fabricated resources)
- User roadmap editing with prerequisite validation
- Graceful AI degradation (`mode = simple`) per Constitution Principle IV
- 104-week execution ceiling with `plan-infeasible` handling

---

## Post-MVP Features (P2 Priority)

### Phase 6: Jalali Weekly Planning & Scheduling
**Branch:** `feature/jalali-weekly-planner`
- Jalali calendar integration (Saturday start, `1405-W28` format)
- Weekly task breakdown and completion tracking
- Busy week capacity adjustment (0%, 25%, 50%)
- Holiday occasion detection (Nowruz, Ramadan)
- iCal feed generation with rotatable tokens
- Adaptive replanning triggers

### Phase 7: Resource Catalog & Commercial Neutrality
**Branch:** `feature/resource-catalog-neutrality`
- 3,000+ curated learning resources with quality scoring
- Strict commercial neutrality (zero affiliate bias in ranking)
- Iranian accessibility labels (`direct`, `limited`, `fx_payment`)
- Counterfactual ranking audits per Constitution Principle I
- Broken link reporting and alternative suggestions
- Public methodology disclosure at `/methodology`

### Phase 8: Job Market Readiness & Next Steps
**Branch:** `feature/readiness-assessment`
- Mathematical readiness calculation (coverage percentage, not employment probability)
- Historical readiness tracking and threshold notifications
- CloudEvent emission (`masir.goal.readiness_reached`)
- Actionable next step links to Resana job search
- Configurable thresholds (50-90%, default 70%)

---

## Platform Integration Features (P3 Priority)

### Phase 9: Multi-Channel Notifications & Comms
**Branch:** `feature/notification-system`
- Multi-channel delivery (Bale, Telegram, SMS, Email)
- Jalali-based scheduling with anti-spam logic
- Quiet hours and adaptive frequency based on engagement
- Progress milestone and market change alerts
- Integration with Iranian communication platforms

### Phase 10: MCP Server for External AI Integration
**Branch:** `feature/mcp-server`
- Model Context Protocol server implementation (`/mcp` endpoint)
- 5 streaming tools: `search_roles`, `analyze_skill_gaps`, `generate_learning_plan`, `check_resource_accessibility`, `track_progress`
- Server-Sent Events (SSE) transport
- Persian/English response adaptation
- Rate limiting (100 calls/hour per user)

### Phase 11: Privacy, Data Sovereignty & 72-Hour Purge
**Branch:** `feature/privacy-data-sovereignty`
- Complete data export functionality (72-hour SLA)
- Account deletion with purge verification
- Grant-based permission system
- Row-level security with tenant isolation
- GDPR-compliant data handling
- Privacy-first design patterns

---

## System Polish & Quality

### Phase 12: Polish & Cross-Cutting Concerns
**Branch:** `phase/polish-quality`
- Progressive Web App (PWA) implementation with offline caching
- WCAG 2.2 AA accessibility compliance
- End-to-end Playwright testing (Persian/English, desktop/mobile)
- Performance optimization (API p95 ≤ 200ms, roadmap ≤ 30s)
- Production deployment configurations
- Comprehensive monitoring and observability

---

## Development Workflow

### Dependency Flow
```
Phase 1 (Setup) → Phase 2 (Foundation) → Phases 3-12 (Parallel)
                                      ↓
                    MVP = Phases 3, 4, 5 Complete
                                      ↓  
                    Post-MVP = Phases 6, 7, 8 Complete
                                      ↓
                    Platform = Phases 9, 10, 11 Complete
                                      ↓
                    Production Ready = Phase 12 Complete
```

### Branch Naming Convention
- Infrastructure: `phase/{phase-name}`
- Features: `feature/{feature-name}`
- Hotfixes: `hotfix/{issue-description}`
- Releases: `release/{version-number}`

### Quality Gates
Each branch must pass:
- Constitution compliance verification
- Contract testing with Schemathesis
- Persian/English localization testing
- Three-theme design system validation
- Performance benchmarks per phase requirements

### Merge Strategy
- All branches merge to `main` via pull request
- Require Constitution Check passage
- Minimum 85% Python coverage, 80% TypeScript coverage
- E2E testing with Playwright across all supported scenarios
- Performance validation against targets

---

## Constitutional Compliance

Every phase implementation must adhere to:

**I. Honest Career Guidance**: Range estimates only, no employment guarantees, transparent market statistics
**II. Privacy & User Sovereignty**: Grant-based permissions, 72-hour export/purge SLA
**III. Iran-First Accessibility**: Jalali calendar, local fonts, RTL support, resource accessibility audits
**IV. Deterministic Core Planning**: Mathematical algorithms, AI degradation fallbacks
**V. Quality Gates & Contract Testing**: 85%+ coverage, contract validation, comprehensive E2E testing

Each merge requires explicit constitutional compliance sign-off from the implementation team.