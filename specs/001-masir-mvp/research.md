# Phase 0 Research: Masir MVP Technical Decisions

**Generated**: 2026-10-05 | **Feature**: Masir MVP - Career Path Planning Platform

## Research Methodology

All technical decisions below are derived from:
1. Existing Resana Engineering Standards (`docs/rules/engineering-handbook.md`)
2. Masir Constitution requirements (`.specify/memory/constitution.md`)
3. Analysis of sibling project `jaryan` architectural patterns
4. Persian accessibility and Iran-specific constraints

## Core Technology Stack Decisions

### Backend Language & Framework
**Decision**: Python 3.14 + FastAPI 0.142
**Rationale**: 
- Mandated by Resana Engineering Standard (overrides any other language mentions)
- FastAPI provides automatic OpenAPI generation for contract testing
- Async/await support essential for high-concurrency roadmap generation
- Rich ecosystem for ML/AI integration (future LLM enhancements)
**Alternatives considered**: Django (rejected - too heavyweight), Flask (rejected - no async support)

### Frontend Framework
**Decision**: Next.js 16 + React 19 + TypeScript 7
**Rationale**:
- App Router provides optimal SSR/SSG for public role pages (SEO)
- Server Components reduce client bundle size (critical for Iran bandwidth)
- Built-in PWA support for offline weekly plans
- Excellent RTL support required for Persian-first UI
**Alternatives considered**: Vue.js (rejected - team expertise), SvelteKit (rejected - smaller ecosystem)

### Database Architecture
**Decision**: PostgreSQL 18 with isolated schemas per service
**Rationale**:
- CloudNativePG provides Kubernetes-native high availability
- Row-level security (RLS) essential for multi-tenant organizational data
- JSON columns support flexible skill taxonomy evolution
- Proven performance at Resana scale (10k+ concurrent users)
**Alternatives considered**: MongoDB (rejected - ACID requirements), MySQL (rejected - weaker JSON support)

### Caching & Session Management
**Decision**: Valkey 9 (Redis fork)
**Rationale**:
- Required for distributed locks during roadmap generation
- Anti-spam logic for notification scheduling
- Idempotency key storage (24-hour retention)
- Better licensing than Redis for commercial use
**Alternatives considered**: Redis (rejected - licensing), In-memory (rejected - multi-pod requirements)

## Architecture Patterns

### Event-Driven Communication
**Decision**: Transactional Outbox + CloudEvents via Kafka/Redpanda
**Rationale**:
- Ensures atomicity between state changes and event publishing
- CloudEvents standard provides schema evolution flexibility
- Required for integration with Core platform (`masir.goal.readiness_reached`)
- Idempotent consumers prevent duplicate processing
**Alternatives considered**: Direct HTTP calls (rejected - reliability), Message queues (rejected - ordering guarantees)

### Authentication & Authorization
**Decision**: OAuth Grant system with Core platform integration
**Rationale**:
- "Sign in with Resana" provides seamless user experience
- Grant-based permissions satisfy privacy constitution requirements
- Explicit consent for profile data import (Grant revocation = data choice)
- Consistent with existing Resana ecosystem patterns
**Alternatives considered**: JWT tokens (rejected - grant granularity), Session cookies (rejected - mobile support)

### Multi-Service Deployment
**Decision**: Independent services with shared libraries in monorepo
**Rationale**:
- `masir-planner` can scale independently during high-demand periods
- Clear separation between deterministic core and presentation layers
- Shared event schemas prevent contract drift
- Single CI/CD pipeline reduces operational complexity
**Alternatives considered**: Microservices (rejected - operational overhead), Monolith (rejected - scaling constraints)

## Persian & Accessibility Implementation

### Calendar System
**Decision**: Jalali calendar with Saturday week start (1405-W28 format)
**Rationale**:
- Constitutional requirement for Iran-first accessibility
- Native support prevents date conversion errors
- Automatic holiday detection (Nowruz, Ramadan) for capacity planning
- Industry standard format for Iranian applications
**Alternatives considered**: Gregorian with conversion (rejected - error-prone), Dual calendar (rejected - UI complexity)

### Font & Asset Strategy
**Decision**: Local font assets (Vazirmatn, Sora, IRANYekan) with font-display: swap
**Rationale**:
- Constitutional requirement - no external CDN dependencies
- Ensures consistent rendering under network restrictions
- Supports both Persian and English typography needs
- Optimized WOFF format for bandwidth efficiency
**Alternatives considered**: Google Fonts (rejected - accessibility), Web fonts CDN (rejected - blocking risk)

### Theme System Architecture
**Decision**: CSS custom properties with data-theme attribute switching
**Rationale**:
- Exactly 3 themes mandated by design system (day/night/dark-blue)
- CSS properties enable smooth transitions between themes
- SSR-compatible (no FOUC - Flash of Unstyled Content)
- Supports both automatic and manual theme selection
**Alternatives considered**: CSS-in-JS (rejected - performance), SASS variables (rejected - runtime switching)

## Performance & Scaling Decisions

### Roadmap Generation Strategy
**Decision**: Async worker pattern with deterministic fallback
**Rationale**:
- Constitutional requirement - deterministic core must work without LLM
- p95 ≤ 30 seconds target requires background processing
- Queue-based system prevents timeout issues
- Graceful degradation to template-based planning when AI unavailable
**Alternatives considered**: Synchronous generation (rejected - timeout risk), Pre-computed plans (rejected - personalization loss)

### Caching Strategy
**Decision**: Multi-layer caching (24h market demand, user session, static assets)
**Rationale**:
- Market data aggregation expensive - cache with sample size metadata
- User skill assessments rarely change - session-level caching
- Static role templates - CDN caching with Iran-accessible endpoints
- Weekly plan offline caching in PWA service worker
**Alternatives considered**: No caching (rejected - performance), Database-only (rejected - query load)

### Mobile & Offline Support
**Decision**: Progressive Web App with selective offline caching
**Rationale**:
- Constitutional PWA requirement for offline weekly plans
- Service worker caches current week's tasks only (storage efficiency)
- Background sync for task completion when network returns
- Native app store deployment optional (PWA-first approach)
**Alternatives considered**: Native apps (rejected - maintenance cost), Full offline (rejected - storage constraints)

## Security & Compliance Decisions

### Data Privacy Implementation
**Decision**: Explicit data boundaries with 72-hour purge capability
**Rationale**:
- Constitutional requirement - career data is highly sensitive
- Zero cross-exposure to employer-facing products (Kadr, Ahanroba)
- Complete data export in standard JSON format
- Automated purge across all storage engines (PostgreSQL, Valkey, archives)
**Alternatives considered**: Soft deletion (rejected - privacy requirements), Manual processes (rejected - SLA compliance)

### Commercial Neutrality Enforcement
**Decision**: Automated ranking audits with counterfactual testing
**Rationale**:
- Constitutional requirement - no paid placement in resource recommendations
- Weekly automated audits verify affiliate links don't influence ranking
- Mathematical verification on each release
- Transparent methodology published on `/methodology` page
**Alternatives considered**: Manual audits (rejected - scaling), Honor system (rejected - constitutional violation)

### Container Security
**Decision**: Multi-stage builds with non-root users (UID 10001)
**Rationale**:
- Engineering standard requirement for all services
- Read-only root filesystem with temporary mounts
- SBOM and provenance attestations for supply chain security
- Kyverno admission policies enforce signature verification
**Alternatives considered**: Root containers (rejected - security), Single-stage builds (rejected - image size)

## Integration Decisions

### MCP Server Implementation
**Decision**: FastAPI endpoints under `/mcp` path with streaming responses
**Rationale**:
- Specification requirement - 5 MCP tools for external integration
- Streaming HTTP server pattern supports real-time roadmap generation
- Integrated with main API reduces operational complexity
- Standard tool definitions for cross-platform compatibility
**Alternatives considered**: Separate MCP service (rejected - complexity), WebSocket server (rejected - client compatibility)

### Testing Strategy
**Decision**: Multi-tier testing with contract-first approach
**Rationale**:
- Constitutional requirement - comprehensive quality gates
- OpenAPI-driven contract testing prevents breaking changes
- Hypothesis property-based testing for deterministic algorithms
- Playwright E2E testing covers Persian/English and RTL/LTR layouts
**Alternatives considered**: Unit testing only (rejected - integration gaps), Manual testing (rejected - scale requirements)

## Deployment & Operations Decisions

### Kubernetes Deployment Strategy
**Decision**: Helm charts with GitOps via Argo CD
**Rationale**:
- Engineering standard mandates Kubernetes 1.37 + Helm
- GitOps prevents manual cluster changes
- Environment promotion through repository branches
- Automated rollback on health check failures
**Alternatives considered**: Direct kubectl (rejected - GitOps requirement), Docker Compose (rejected - production scale)

### Database Migration Strategy
**Decision**: Expand-Migrate-Contract with Alembic PreSync hooks
**Rationale**:
- Constitutional requirement for zero-downtime deployments
- Alembic migrations in Argo CD PreSync phase
- Three-phase lifecycle prevents data loss during schema changes
- Backward compatibility maintained during migration windows
**Alternatives considered**: Maintenance windows (rejected - availability requirements), Direct schema changes (rejected - safety)

## Risk Mitigation

### Iran Accessibility Continuity
**Decision**: Domestic CDN fallbacks with accessibility monitoring
**Rationale**:
- Weekly accessibility audits from Iranian IP addresses
- Automatic failover to domestic mirror resources
- Resource metadata includes access status (direct/limited/fx_payment)
- Alternative suggestions for blocked resources
**Alternatives considered**: Single access path (rejected - reliability), Manual monitoring (rejected - scale)

### LLM Dependency Management
**Decision**: Deterministic core with optional AI enhancement
**Rationale**:
- Constitutional requirement - system must work without LLM
- Template-based roadmap generation as fallback
- Clear user notification when operating in simple mode
- Cost quota enforcement with graceful degradation
**Alternatives considered**: LLM-required system (rejected - constitutional violation), Pre-generated content (rejected - personalization)

All research decisions align with constitutional principles and engineering standards. Ready to proceed to Phase 1 design.