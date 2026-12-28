<!--
Sync Impact Report:
- Version change: 1.0.0 → 1.0.1
- List of modified principles:
  * None.
- Added sections:
  * None.
- Removed sections:
  * None.
- Follow-up TODOs:
  * None.
- Other changes:
  * UI Compliance: Frontend updated to adhere strictly to the `jaryan-web` reference design system as mandated by constitution section III.
-->

# Masir (مسیر) Constitution

## Core Principles

### I. Honest Career Guidance & Market Truth (Non-Negotiable)
Masir exists to bridge the gap between Iranian job market requirements and personalized career development without deceptive optimism.
- **Range-Based Estimates Only**: All timeline, workload, and completion estimates MUST be expressed as realistic ranges (e.g., "22 to 26 weeks"). The system MUST NEVER provide single-point guarantees, express certainty about hiring, or promise employment outcomes.
- **Readiness as Requirement Coverage**: The "Readiness" metric MUST strictly denote the mathematical coverage percentage of active market posting requirements by verified learner skills. It MUST NEVER be described as or conflated with "probability of employment" or "hiring likelihood."
- **Statistically Grounded Market Views**: Every market statistic displayed MUST include its underlying sample size (`sample_size`), geographical region, data source, and observation window. Slices with fewer than 30 postings MUST display an explicit "market data insufficient" badge and fall back to curated role templates without percentage projections.
- **Commercial Neutrality in Recommendations**: Affiliate partnerships, commercial commissions, or sponsor relationships MUST NEVER factor into resource retrieval, ranking algorithms, or roadmap construction. All affiliate links MUST display conspicuous disclosure tags, and users MUST be provided with toggleable preferences for non-affiliate and free-first resources. Neutrality MUST be mathematically verified on every release and weekly via counterfactual audits.

### II. Privacy, Consent & User Sovereignty (Career Intentions Are Sensitive)
A user's intent to switch careers, upskill, or seek new employment is strictly confidential and sensitive personal data.
- **Zero Cross-Exposure**: Learner goals, skill self-assessments, roadmap progress, and activity timestamps MUST NEVER be exposed to current employers, leaked to employer-facing products (e.g., Kadr ATS, Ahanroba sourcing), or surfaced in public profiles without active, explicit user Grants.
- **Explicit Grant Ingestion**: Ingestion of skills or experience data from Core profiles requires explicit OAuth Grant verification (`GET /platform/v1/grants/check`). Grant revocation MUST immediately terminate external profile synchronization and offer the user an immediate choice to retain or purge imported skill records.
- **Data Subject Rights & 72-Hour Purge**: Users retain absolute ownership of their historical records. Full data exports (`GET /v1/me/export`) and complete account purges (`DELETE /v1/me`) MUST execute within 72 hours across all storage engines (PostgreSQL, Valkey cache, Outbox archives).
- **Aggregated Organizational Governance**: Institutional programs (universities, bootcamps) are permitted access only to anonymized, cohort-level metrics for groups exceeding a mandatory minimum of 10 active learners. Counselor access to an individual learner's roadmap requires an independent, revocable `org_share` Grant.

### III. Iran-First Accessibility, Offline Resilience & Universal Design
Masir is engineered to deliver uninterrupted, high-performance career guidance under domestic network constraints and localized calendars.
- **Native Jalali Temporal Alignment**: The primary calendar is Jalali with weeks starting on Saturday (`1405-W28`). The planning engine MUST natively account for Iranian holidays, university exam cycles, Nowruz, and Ramadan with proactive capacity adjustments and blameless replanning.
- **Domestic Asset Autonomy**: All fonts (`Vazirmatn`, `Sora`, `IRANYekan`), styles, scripts, and media MUST be packaged locally and served without dependencies on blocked external CDNs or Google Fonts.
- **Resource Domestic Accessibility Audits**: 100% of catalog resources MUST maintain verified accessibility metadata tested from within Iran (`direct`, `limited`, `fx_payment`). Whenever a resource is flagged as restricted, the system MUST suggest accessible domestic or open alternatives.
- **Universal Multi-Theme & RTL Standard**: Client applications MUST implement exactly three first-class themes (`day`, `night`, and `dark-blue`), RTL-first layout semantics with mirrored directional icons, full keyboard navigation, and WCAG 2.2 AA contrast compliance.
- **Offline Progressive Web Capability**: Mobile and web clients MUST support offline access to current weekly schedules via Service Worker caching, permitting offline task check-offs that reconcile deterministically upon network reconnection.

### IV. Deterministic Core Planning with Governed AI Assistance
The architectural core of roadmap generation and prerequisite resolution MUST remain mathematically deterministic, transparent, and resilient to LLM unavailability.
- **Deterministic Skill Topology**: Skill dependency graphs, gap prioritization formulas (`priority = demand × (required − current) × prerequisite_boost`), and baseline weekly hour allocation MUST be computed deterministically from the standardized `skills` taxonomy.
- **Constrained Generative Synthesis**: Large Language Models are strictly auxiliary, employed solely for syntactic synthesis (milestone prose, practice project briefs, natural language goal parsing) within strict JSON Schema constraints over the deterministic skeleton.
- **Closed Catalog Integrity**: The planning engine MUST enforce a hard validation gate: zero fabricated resources (every resource ID MUST exist and be active in the catalog), zero prerequisite ordering violations, and strict execution ceilings (plans exceeding 104 weeks MUST return `plan-infeasible`).
- **Graceful Non-AI Degradation**: If the AI gateway or external LLMs become unreachable or exceed cost quotas, the planner MUST automatically degrade to `mode = simple` (generating structured roadmaps from curated role templates and deterministic skill ordering) with transparent user notification, ensuring zero service downtime.

### V. Comprehensive Quality Gates, Contract Testing & AI Evals
Reliability, performance, and ethical safety are enforced continuously via automated verification pipelines.
- **Multi-Tier Testing Discipline**: Code changes MUST pass all testing tiers prior to merge:
  - Unit tests: Python (pytest + Hypothesis) with domain logic coverage ≥ 95% and overall backend coverage ≥ 85%; TypeScript (Vitest + Testing Library) coverage ≥ 80%.
  - Integration tests: End-to-end repository and transactional logic verified using Testcontainers (PostgreSQL 18, Valkey 9, Redpanda Kafka).
  - Contract testing: OpenAPI specifications validated using Schemathesis (zero 5xx responses or schema discrepancies) and breaking change prevention via `oasdiff`.
  - E2E & A11y: Playwright test suites covering critical user flows in both Persian and English across desktop and mobile, with automated axe accessibility checks.
- **Golden AI Evaluations**: No prompt version (`prompts/masir/*`) or model transition may be released without passing domain-specific Eval benchmarks (counterfactual demographic neutrality ≥ 90%, zero fabricated resources, realism score ≥ 4/5, tag accuracy ≥ 0.85).
- **Immutable Deployment Quality**: Merging to `main` requires green status across all CI checks. Production deployments require signed container images from GHCR validated by Kyverno admission policies.

## Architecture & Engineering Standards

### 1. Technology Stack & Component Topology
All services under the `masir` namespace adhere to the Resana Engineering Standard:
- **`masir-web`**: Next.js 16 (React 19, TypeScript 7, Tailwind CSS 4, `@resana/ui`, standalone output). Responsible for goal discovery, interactive roadmap visualization, weekly planning, and PWA offline support. Communicates exclusively with `masir-api`.
- **`masir-api`**: Python 3.14 + FastAPI 0.142 + Pydantic 2.13 + SQLAlchemy 2.1 (async) + Uvicorn. Exposes REST endpoints (`/v1/*`) and MCP tools (`/mcp`), validates authentication and grants, executes transactional outbox publishing, and coordinates asynchronous planning jobs.
- **`masir-planner`**: Python worker handling market demand aggregation, deterministic gap priority computation, LLM roadmap drafting, and catalog neutrality verification.
- **`masir-catalog`** (module in planner): Curated learning resources, link checking from inside Iran, "I can…" statement versioning, and taxonomy re-tagging.
- **`masir-nudges`** (module in API): Timezone-aware weekly schedule distribution, anti-spam backoff, and reminder dispatches via Valkey and Core `comms`.

### 2. Data Persistence, Isolation & Transactions
- **Database Isolation**: Masir maintains dedicated PostgreSQL schemas (`api`, `planner`, `catalog`) on isolated CloudNativePG clusters. Cross-service database access is strictly prohibited.
- **Transactional Outbox Pattern**: State mutations and outbound domain events (`masir.roadmap.created`, `masir.milestone.completed`, `masir.goal.readiness_reached`) MUST be recorded in the same database transaction via an `outbox` table and relayed asynchronously to Kafka.
- **Event Contracts & Minimal Data Payloads**: Published CloudEvents MUST contain only identifiers, timestamps, and enumerated state indicators. Free text, numeric estimates, and personal identifiable information (PII) MUST NOT be included in event payloads.
- **Idempotent Consumers**: All event consumers MUST record incoming CloudEvent IDs in a `processed_events` table with a minimum 7-day retention window to prevent duplicate processing.
- **Row-Level Security**: Multi-tenant institutional data MUST enforce Row-Level Security (RLS) keyed on `tenant_id`.

### 3. API Contracts & Service Communications
- **Standardized RFC 9457 Errors**: All API errors MUST return `application/problem+json` with stable URIs (`https://masir.resana.ai/problems/<slug>`), unique trace IDs, and localized bilingual titles/details.
- **Idempotency & Concurrency Controls**: Effectful POST operations MUST support `Idempotency-Key` headers cached in Valkey for 24 hours. Resource modifications MUST support optimistic concurrency locking via `ETag` and `If-Match` headers.
- **Cursor Pagination**: Collection endpoints MUST implement cursor-based pagination utilizing base64-encoded `[created_at, id]` tuples.

### 4. Container & Infrastructure Security
- **Hardened OCI Images**: Container images MUST use multi-stage builds, execute as unprivileged non-root users (UID/GID 10001), enforce read-only root filesystems with transient `/tmp` mounts, and provide complete SBOM and provenance attestations.
- **Kubernetes Hardening**: Workloads deploy to Kubernetes 1.37 under Pod Security Standards `restricted` mode, protected by NetworkPolicies with default-deny egress, resource requests/limits, triple-probe health verification, and Kyverno image signature enforcement.

## Development Workflow & Quality Gates

### 1. Source Control & Release Governance
- **Trunk-Based Delivery**: All development flows through feature branches into `main` via squash merges with Conventional Commit syntax (`feat:`, `fix:`, `docs:`, `perf:`).
- **Automated Versioning**: Semantic versioning and changelogs are managed deterministically via `release-please`. The Helm chart version and application versions MUST remain synchronized.
- **GitOps Promotion**: Environments (staging and production) are reconciled strictly through Argo CD tracking `resana-ai/gitops`. Manual cluster changes are prohibited.

### 2. Zero-Downtime Database Evolutions
- **Expand-Migrate-Contract**: Database schema changes MUST follow the three-phase lifecycle:
  1. *Expand*: Add new columns or tables as nullable or default-valued without altering existing structures.
  2. *Migrate*: Deploy application versions that write dual records and run asynchronous background data backfills.
  3. *Contract*: Deprecate and remove obsolete columns in subsequent release cycles after all active consumers transition.
- **PreSync Migrations**: Alembic migrations MUST execute within Argo CD `PreSync` hooks prior to rolling updates of service pods.

### 3. Definition of Done (DoD)
A feature or change is considered complete ONLY when:
1. Complete implementation adheres to the architectural boundaries and principle rules herein.
2. Full automated test coverage meets or exceeds established thresholds (unit, integration, contract, E2E, a11y).
3. Container images compile with zero `CRITICAL` or `HIGH` vulnerabilities reported by Trivy.
4. UI components reflect design system tokens, support all 3 themes, RTL/LTR layouts, and passing Playwright visual regression snapshots.
5. All documentation, API schemas, and interactive demo assets are updated in lockstep.

## Governance

### 1. Supremacy of the Constitution
This constitution represents the supreme technical and architectural contract for the Masir project. It supersedes informal team conventions, runtime shortcuts, ad-hoc feature requests, and contradictory external guidelines.

### 2. Amendment Procedure
- **Formal Proposal**: Amendments to this constitution MUST be submitted via a dedicated Pull Request titled `docs: amend constitution to vX.Y.Z`.
- **Impact Analysis**: The proposal MUST include a Sync Impact Report detailing modified principles, added or removed constraints, backward compatibility analysis, and migration plans for impacted components.
- **Approval Consensus**: Constitutional amendments require formal review and explicit approval from repository maintainers and architecture leads.

### 3. Semantic Versioning Policy
Constitutional versions increment in accordance with semantic principles:
- **MAJOR (X.0.0)**: Removal, fundamental alteration, or backward-incompatible redefinition of Core Principles or Governance rules.
- **MINOR (1.X.0)**: Addition of new principles, architectural standards, or substantial expansions of governance requirements.
- **PATCH (1.0.X)**: Wording refinements, typo corrections, reference updates, and non-semantic clarifications.

### 4. Continuous Compliance Reviews
- **Pull Request Audits**: Code reviews MUST explicitly verify that incoming code and schema modifications satisfy all non-negotiable principles defined in this constitution.
- **Runtime Integrity Checks**: Automated audits (e.g., weekly ranking neutrality verification, link reachability checks, and AI Eval regression tests) serve as active governance monitors. Failures in these monitors MUST trigger high-priority remediation issues.

**Version**: 1.0.1 | **Ratified**: 2026-10-05 | **Last Amended**: 2026-10-07
