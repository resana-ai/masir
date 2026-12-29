# Build, Run, and Shared AI Architecture Guide

> Running Masir is described in the [README](../../README.md). The LiteLLM key, the Prism `platform-mock`, Valkey and
> the `planner` worker that this document describes are gone: Masir uses a running Resana Core.

> **Resana Engineering Standard Compliant**  
> Covers: Masir Microservice, Resana Core Platform Integration, Shared LiteLLM AI Gateway, Backend (Python 3.14 / FastAPI), Frontend (Next.js 16 / React 19), Database (PostgreSQL 18 / CloudNativePG), and Kubernetes 1.37 (Helm & GitOps).

---

## Table of Contents

1. [Executive Summary & System Context](#1-executive-summary--system-context)
2. [Shared AI Integration (LiteLLM Gateway)](#2-shared-ai-integration-litellm-gateway)
3. [Backend Architecture & Build/Run](#3-backend-architecture--buildrun)
   - [3.1 Prerequisites & Toolchain](#31-prerequisites--toolchain)
   - [3.2 Environment Configuration](#32-environment-configuration)
   - [3.3 Running `masir-api`](#33-running-masir-api)
   - [3.4 Running `masir-planner`](#34-running-masir-planner)
   - [3.5 Testing Suite & Quality Gates](#35-testing-suite--quality-gates)
4. [Frontend Architecture & Build/Run](#4-frontend-architecture--buildrun)
   - [4.1 Toolchain & Dependencies](#41-toolchain--dependencies)
   - [4.2 Local Development Server](#42-local-development-server)
   - [4.3 Production Standalone Build](#43-production-standalone-build)
   - [4.4 Typed API Client Generation](#44-typed-api-client-generation)
5. [Database & Messaging Infrastructure](#5-database--messaging-infrastructure)
   - [5.1 PostgreSQL 18 & Schema Isolation](#51-postgresql-18--schema-isolation)
   - [5.2 Database Migrations (Alembic)](#52-database-migrations-alembic)
   - [5.3 Valkey 9 (Distributed Caching & Locks)](#53-valkey-9-distributed-caching--locks)
   - [5.4 Kafka & Redpanda (Transactional Outbox)](#54-kafka--redpanda-transactional-outbox)
6. [Full-Stack Local Development with Docker Compose](#6-full-stack-local-development-with-docker-compose)
   - [6.1 Complete Compose Specification](#61-complete-compose-specification)
   - [6.2 Starting and Verifying the Local Stack](#62-starting-and-verifying-the-local-stack)
7. [Containerization & Image Build Pipeline](#7-containerization--image-build-pipeline)
   - [7.1 Multi-Stage Dockerfiles](#71-multi-stage-dockerfiles)
   - [7.2 Multi-Architecture Builds (`docker-bake.hcl`)](#72-multi-architecture-builds-docker-bakehcl)
8. [Kubernetes & Production Deployment](#8-kubernetes--production-deployment)
   - [8.1 Helm Chart Structure & `resana-service` Library](#81-helm-chart-structure--resana-service-library)
   - [8.2 Pod Security Standards (Restricted)](#82-pod-security-standards-restricted)
   - [8.3 Ingress with Envoy Gateway (Gateway API)](#83-ingress-with-envoy-gateway-gateway-api)
   - [8.4 Auto-scaling with HPA and KEDA](#84-auto-scaling-with-hpa-and-keda)
   - [8.5 GitOps with Argo CD & Progressive Canary Rollouts](#85-gitops-with-argo-cd--progressive-canary-rollouts)
9. [Operational Verification & Runbook](#9-operational-verification--runbook)

---

## 1. Executive Summary & System Context

**Masir (مسیر)** is the career navigation and structured skill-acquisition platform in the Resana AI ecosystem. It bridges the gap between verified Iranian job market requirements and actionable learning milestones.

```mermaid
flowchart TB
    subgraph Clients["User Ingress"]
        C1["Job Seekers (Talent Suite)<br/>PWA & Web"]
        C2["AI Agents & Tool Callers<br/>MCP Clients"]
    end

    GW["Envoy Gateway API<br/>masir.resana.ai"]

    subgraph MasirNamespace["Product Namespace: masir"]
        WEB["masir-web<br/>Next.js 16 · React 19"]
        API["masir-api<br/>FastAPI · REST + MCP Host"]
        PLANNER["masir-planner<br/>Python · Graph Solver & Worker"]
        PG[("PostgreSQL 18<br/>CloudNativePG (api, planner, catalog)")]
        VK[("Valkey 9<br/>Cache & Locks")]
        KF{{"Kafka / Redpanda<br/>CloudEvents Outbox"}}
    end

    subgraph Substrate["Shared AI Substrate"]
        LLM["LiteLLM Gateway<br/>(Shared Gateway)"]
    end

    subgraph CorePlatform["Resana Core: resana-backend"]
        AUTH["Identity & OIDC<br/>/platform/v1/authz"]
        COMMS["Comms Service<br/>Bale / SMS / Push / Email"]
        TAX["Skills Taxonomy<br/>ESCO / ISCO"]
    end

    C1 --> GW
    C2 --> GW
    GW --> WEB
    GW --> API
    WEB -->|"BFF / API Calls"| API
    API --> PG
    API --> VK
    API --> KF
    KF --> PLANNER
    PLANNER --> PG
    PLANNER -->|"OpenAI-Compatible Calls<br/>(chat-default)"| LLM
    API -->|"Token Validation"| AUTH
    API -->|"Nudges / Notifications"| COMMS
    PLANNER -->|"Skill Normalization"| TAX
```

### Key Principles from Engineering Standards
1. **Repository Boundary**: Masir is a self-contained product repository (`resana-ai/masir`).
2. **Standard Tech Stack**: Python 3.14 + FastAPI 0.142 on the backend; Next.js 16 + React 19 + TypeScript 7 on the frontend.
3. **Dedicated Data Stores**: Masir owns its PostgreSQL database (isolated schemas `api`, `planner`, `catalog`); no microservice touches another microservice's database.
4. **AI Gateway Integration**: Microservices speak the OpenAI wire protocol directly to the shared LiteLLM gateway (`LITELLM_BASE_URL`) using LiteLLM-issued virtual keys (`LITELLM_API_KEY`). Services never hold third-party provider keys.

---

## 2. Shared AI Integration (LiteLLM Gateway)

This service uses the shared LiteLLM gateway. See
[shared-ai-architecture.md](shared-ai-architecture.md) in this directory
for the architecture that is common to all Resana services.

Masir-specific AI details:

- **Client**: The current `masir-planner` has dead `openai` and `anthropic` dependencies in `pyproject.toml` and no active client instantiation. The target architecture is an OpenAI-compatible client (using standard `openai` SDK or async `httpx`) pointed directly at LiteLLM (`LITELLM_BASE_URL`).
- **Env vars**:
  - `LITELLM_BASE_URL`: Base URL of the shared LiteLLM OpenAI-compatible endpoint (e.g., `https://litellm.internal.resana.ai/v1`).
  - `LITELLM_API_KEY`: Virtual API key issued by LiteLLM for Masir authentication and quota attribution.
  - `LITELLM_TIMEOUT_SECONDS`: Client per-request timeout (recommended: `8` seconds).
  - `LITELLM_MAX_RETRIES`: Transient failure retry count (recommended: `2`).
  - `AI_SIMPLE_FALLBACK`: Boolean flag (`true`/`false`) toggling non-AI degradation when gateway is unavailable.
- **Aliases used (or TBD per D3)**:
  - `chat-default` for role matching explanation, milestone outcome synthesis, project brief drafting, and blameless replanning messages.
  - `embed-default` (TBD per D3) if dense vector search / semantic embedding is added for role or skill discovery.
  - `rerank-default` (TBD per D3) if document reranking is added for learning resource catalog matching.
- **Simple-mode fallback**: When LiteLLM is unreachable, times out, or when `AI_SIMPLE_FALLBACK=true`, `masir-planner` executes `SimplePlanner` (`simple_planner.py`), which generates a deterministic template-based roadmap from the static role catalog and topological prerequisite sort with zero LLM synthesis (`mode = simple`). Masir has chosen an internal execution target of `< 500ms` for this heuristic fallback to ensure uninterrupted user progress.
- **MCP tools**: Masir implements and exposes 5 registered tools via its FastMCP server mounted at `/mcp` (in compliance with SAI-06):
  1. `search_roles`: Career role search with market demand stats.
  2. `analyze_skill_gaps`: Gap analysis between candidate competencies and target role requirements.
  3. `generate_learning_plan`: Synthesized roadmap generation with milestone sequencing.
  4. `check_resource_accessibility`: Iranian network accessibility audits (direct, limited, fx_payment).
  5. `track_progress`: Blameless progress tracking and velocity range calculation.
- **`prompts/`**: Currently missing from the repository (tracked under SAI-05). Needs to be populated with versioned prompt templates and evaluation suites (`golden.jsonl` + `eval.py`) owned directly by this repository.

---

## 3. Backend Architecture & Build/Run

### 3.1 Prerequisites & Toolchain

- **Python**: Version `3.14` (or `3.12+` in development)
- **uv**: Version `0.12+` (Fast Python package manager and workspace orchestrator)
- **PostgreSQL**: Version `18` (or Docker image `postgres:18-alpine`)
- **Valkey**: Version `9` (or `valkey:8-alpine` / `valkey:9-alpine`)
- **Kafka**: Redpanda `v26.2+` or Apache Kafka `3.8+`

### 3.2 Environment Configuration

Create a local `.env` in the project root:

```bash
# General
ENV=dev
DEBUG=true

# Database (PostgreSQL 18)
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=masir
POSTGRES_USER=masir
POSTGRES_PASSWORD=masir
DATABASE_URL=postgresql+asyncpg://masir:masir@localhost:5432/masir

# Valkey / Redis
VALKEY_HOST=localhost
VALKEY_PORT=6379
VALKEY_URL=redis://localhost:6379/0

# Kafka / Redpanda
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_TOPIC_PLANNING=masir.planning

# Shared LiteLLM AI Gateway
LITELLM_BASE_URL=https://litellm.internal.resana.ai/v1
LITELLM_API_KEY=sk-resana-virtual-key-xxxx
LITELLM_TIMEOUT_SECONDS=8
LITELLM_MAX_RETRIES=2
AI_SIMPLE_FALLBACK=true

# Resana Core Platform Integration
PLATFORM_BASE_URL=http://localhost:8080/platform/v1
PLATFORM_SERVICE_TOKEN=dev_service_token_masir

# Security & CORS
JWT_SECRET=dev_jwt_secret_key_minimum_32_characters_long
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

### 3.3 Running `masir-api`

Install workspace dependencies and run the API server:

```powershell
# 1. Sync workspace dependencies with uv
uv sync

# 2. Run database migrations
cd masir-api
uv run python -m alembic upgrade head
cd ..

# 3. Launch FastAPI with hot reloading on port 8000
uv run python -m uvicorn masir_api.main:app --host 0.0.0.0 --port 8000 --reload
```

- **Swagger Docs**: `http://localhost:8000/docs`
- **OpenAPI Schema**: `http://localhost:8000/openapi.json`
- **Liveness Probe**: `http://localhost:8000/livez`
- **Readiness Probe**: `http://localhost:8000/readyz`

### 3.4 Running `masir-planner`

The planner runs as an asynchronous event-driven worker consuming planning requests:

```powershell
# Run the planner worker
uv run python -m planner.worker
```

### 3.5 Testing Suite & Quality Gates

Run tests with coverage and linting:

```powershell
# Run all unit and contract tests
uv run python -m pytest -q

# Run Ruff linter and formatter checks
uv run python -m ruff check .
uv run python -m ruff format --check .

# Run mypy static type checking
uv run python -m mypy masir-api/src masir-planner/src
```

---

## 4. Frontend Architecture & Build/Run

### 4.1 Toolchain & Dependencies

- **Node.js**: 24
- **Package Manager**: `pnpm` 12, one workspace: `masir-web`, `packages/ui`, `packages/ts-config`
- **Framework**: `Next.js 16` (App Router) + `React 19` + `Tailwind CSS 4`

### 4.2 Local Development Server

```bash
pnpm install
pnpm dev        # http://localhost:3350
```

- Roles, open to all: `/roles`
- Learning resources, open to all: `/resources`
- My goals: `/goals`; the plan of the week: `/week`
- Cohorts of an organisation, for its admins: `/programs`

The variables of the web server are in the README.

### 4.3 Production Standalone Build

```bash
pnpm typecheck
pnpm build
```

The build is in `masir-web/.next/standalone`; `masir-web/.next/static` and `masir-web/public` go next to its `server.js`,
as in `deploy/docker/next.Dockerfile`.

### 4.4 Typed API Client Generation

```bash
make docs       # docs/api/openapi.json from the code, then the web app's types and the reference page
```

---

## 5. Database & Messaging Infrastructure

### 5.1 PostgreSQL 18 & Schema Isolation

Per the Resana Architecture Specification, Masir enforces strict schema isolation:
- `api`: Goals, weekly schedules, user settings, audit logs.
- `planner`: Milestone DAGs, prerequisite dependencies, time estimates.
- `catalog`: Curated learning resources, quality ratings, Iranian accessibility classifications.

#### Mandatory Schema Initialization (`init-db.sql`)
Before starting the application against a clean PostgreSQL instance, run:

```sql
CREATE SCHEMA IF NOT EXISTS api;
CREATE SCHEMA IF NOT EXISTS planner;
CREATE SCHEMA IF NOT EXISTS catalog;

GRANT ALL PRIVILEGES ON SCHEMA api TO masir;
GRANT ALL PRIVILEGES ON SCHEMA planner TO masir;
GRANT ALL PRIVILEGES ON SCHEMA catalog TO masir;

ALTER DATABASE masir SET search_path TO api, planner, catalog, public;
```

### 5.2 Database Migrations (Alembic)

```powershell
cd masir-api
# Generate new migration
uv run alembic revision --autogenerate -m "create_initial_tables"

# Upgrade database to head
uv run alembic upgrade head
```

### 5.3 Valkey 9 (Distributed Caching & Locks)

Used for:
- Idempotency middleware cache (24-hour request deduplication).
- Distributed locks for roadmap generation jobs.
- Weekly nudge dispatch scheduling.

### 5.4 Kafka & Redpanda (Transactional Outbox)

- Outbox table: `api.outbox_events` (committed atomically with business logic).
- Topics:
  - `masir.planning` (Dispatched when a new roadmap is requested).
  - `masir.milestone.completed` (Emitted when a milestone is checked off).
  - `masir.goal.readiness_reached` (Emitted when user crosses readiness threshold).

---

## 6. Full-Stack Local Development with Docker Compose

### 6.1 Complete Compose Specification

To spin up the complete ecosystem locally with all dependencies, mock OIDC, Core Platform API mock, database, and telemetry:

The compose file is [`compose.yaml`](../../compose.yaml): Masir and its database on the network of a running Resana Core.
It starts the migration, the API, the web app, the relay, the consumer and the jobs worker. Fill in the two secrets of
[`.env.example`](../../.env.example) first.

### 6.2 Starting and Verifying the Local Stack

```powershell
# Start all services in the background
docker compose -f compose.yaml up -d --build

# Inspect running services
docker compose ps

# Check logs
docker compose logs -f api
```

---

## 7. Containerization & Image Build Pipeline

### 7.1 Multi-Stage Dockerfiles

All images adhere strictly to **Pod Security Standards (Restricted)**:
- Non-root user with UID `10001:10001`.
- Read-only root filesystem with writable `/tmp` (`emptyDir`).
- Multi-stage build discarding build-time tooling from the final runtime image.

### 7.2 Multi-Architecture Builds (`docker-bake.hcl`)

Build cross-platform OCI images (`linux/amd64` and `linux/arm64`):

```powershell
docker buildx bake --file docker-bake.hcl default
```

Images published to GHCR:
- `ghcr.io/resana-ai/masir/api:<TAG>`
- `ghcr.io/resana-ai/masir/planner:<TAG>`
- `ghcr.io/resana-ai/masir/web:<TAG>`

---

## 8. Kubernetes & Production Deployment

### 8.1 Helm Chart Structure & `resana-service` Library

Masir's Helm chart is located at `deploy/helm/masir/`. It depends on the shared `resana-service` library chart:

```yaml
# Chart.yaml
apiVersion: v2
name: masir
version: 1.0.0
appVersion: "1.0.0"
dependencies:
  - name: resana-service
    version: "~3.0.0"
    repository: oci://ghcr.io/resana-ai/charts
```

### 8.2 Pod Security Standards (Restricted)

All deployments enforce:
```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  runAsGroup: 10001
  fsGroup: 10001
  seccompProfile:
    type: RuntimeDefault
```
Containers drop all capabilities (`capabilities: { drop: ["ALL"] }`) and mount the root filesystem as read-only.

### 8.3 Ingress with Envoy Gateway (Gateway API)

Route definitions map external requests to internal cluster services:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: masir
  namespace: masir
spec:
  parentRefs:
    - name: public
      namespace: envoy-gateway-system
  hostnames:
    - "masir.resana.ai"
  rules:
    - matches:
        - path: { type: PathPrefix, value: /api }
      filters:
        - type: URLRewrite
          urlRewrite:
            path: { type: ReplacePrefixMatch, replacePrefixMatch: / }
      backendRefs:
        - name: masir-api
          port: 8000
    - matches:
        - path: { type: PathPrefix, value: / }
      backendRefs:
        - name: masir-web
          port: 3000
```

### 8.4 Auto-scaling with HPA and KEDA

1. **`masir-api`**: Scaled via Kubernetes HPA on CPU (target 65%) from 2 to 10 replicas.
2. **`masir-web`**: Scaled via Kubernetes HPA on CPU (target 70%) from 2 to 10 replicas.
3. **`masir-planner`**: Scaled via **KEDA ScaledObject** based on Kafka topic lag on `masir.planning` (target: 50 messages/consumer) from 1 to 10 replicas.

### 8.5 GitOps with Argo CD & Progressive Canary Rollouts

Production deployments are automated via Argo CD:
1. CI tests, builds, signs images with `cosign`, and packages the Helm chart to GHCR.
2. A release PR updates `chartVersion` in `resana-ai/gitops/envs/production/products/masir.yaml`.
3. Argo Rollouts performs a 10% canary split, executing automated Prometheus SLO analysis for 5 minutes before progressive promotion to 100%.

---

## 9. Operational Verification & Runbook

### Health Check Verification
```bash
# Verify API
curl -f http://localhost:8000/livez
curl -f http://localhost:8000/readyz

# Verify MCP Server
curl -f http://localhost:8000/mcp

# Verify Web
curl -f http://localhost:3000
```

### Quick Diagnostic Cheat Sheet
| Symptom | Probable Cause | Corrective Action |
|---|---|---|
| `RuntimeError: Missing required schemas: ['api', 'catalog', 'planner']` | PostgreSQL started without executing `init-db.sql`. | Execute `docker/init-db.sql` against the database to create schemas. |
| `FastAPI returns 404 for /api/v1/roles` behind Envoy | Double prefix (`/api` rewrite + router `/api` prefix). | Remove `/api` prefix from router definitions or adjust Gateway API URLRewrite filter. |
| Planner fails to synthesize roadmap | LiteLLM Gateway unreachable and fallback not triggered. | Verify `SimplePlanner` fallback triggers gracefully upon AI timeout. |
| Next.js Docker container exits with `Cannot find module` | Broken standalone file path in Dockerfile (`apps/${APP}`). | Ensure standalone files copy root-level `server.js` or correct subdirectory structure. |
