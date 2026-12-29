# Masir Technical Issues & Remediation Tracker

This directory contains organized, actionable technical issue reports identified during the comprehensive audit of the **Masir** codebase, encompassing AI integration, backend architecture, frontend data connectivity, database schemas, and DevOps/Kubernetes infrastructure.

For AI-related architectural requirements, standards, and anti-patterns (**SAI-01** through **SAI-07**), refer to Section 8 of the authoritative **Resana Shared AI Architecture**: [docs/rules/shared-ai-architecture.md](../docs/rules/shared-ai-architecture.md#8-anti-patterns-to-watch-for-in-each-service).

---

## Issue Registry

| Issue ID | Domain | Title | SAI Tags | Severity | Status |
|---|---|---|:---:|---|---|
| [ISSUE-001](./ISSUE-001-ai-gateway-integration-gap.md) | **Shared AI Integration** | SAI-01 + SAI-02: masir-planner has dead openai/anthropic dependencies and no LiteLLM client; roadmap/role suggestions use string heuristics | `SAI-01`<br/>`SAI-02`<br/>`SAI-04`<br/>`SAI-05` | **HIGH** | **Closed** |
| [ISSUE-002](./ISSUE-002-database-schema-initialization-and-config.md) | **Backend / Database** | Database Schema Initialization Failure & Connection Configuration Ignored | — | **CRITICAL** | **Closed** |
| [ISSUE-003](./ISSUE-003-incomplete-docker-compose-specification.md) | **DevOps / Local Dev** | Incomplete `compose.yaml` Omitting Web, Planner, Kafka, and Platform Mocks | — | **HIGH** | **Closed** |
| [ISSUE-004](./ISSUE-004-docker-build-and-packaging-paths.md) | **Docker / CI** | Next.js Container Build Failures (Missing Lockfile & Invalid Standalone Paths) | — | **HIGH** | **Closed** |
| [ISSUE-005](./ISSUE-005-frontend-mock-data-and-missing-api-client.md) | **Frontend** | Frontend Decoupled from Backend API with Hard-Coded In-Memory Data | — | **MEDIUM** | **Closed** |
| [ISSUE-006](./ISSUE-006-gateway-api-routing-prefix-conflict.md) | **Ingress / Gateway** | HTTPRoute Prefix Stripping Conflicts with FastAPI Route Prefixes (404 Error) | — | **HIGH** | **Closed** |
| [ISSUE-007](./ISSUE-007-helm-chart-missing-resana-service-dependency.md) | **Kubernetes / Helm** | Helm Chart Omits Standard `resana-service` Library Chart Dependency | — | **MEDIUM** | **Closed** |
| [ISSUE-008](./ISSUE-008-makefile-and-tooling-inconsistencies.md) | **Developer Tooling** | Makefile Missing Standard Lifecycle Targets & Windows `uv run` Trampoline Flaw | — | **LOW** | **Closed** |

---

## Severity Definitions

- **CRITICAL**: Completely prevents running or deploying the microservice; causes immediate process crash on startup.
- **HIGH**: Violates foundational architecture standards (e.g., Shared LiteLLM Gateway integration, Gateway API routing, containerization failures) or breaks core user stories.
- **MEDIUM**: Functional deviation, architectural debt, or missing automated client/dependency declarations that impede development velocity.
- **LOW**: Ergonomic or developer tooling conveniences that cause friction in local workflows.

---

## Action Plan & Remediation Roadmap

1. **Immediate (Blocker Removal)**:
   - Fix PostgreSQL schema bootstrap (`docker/init-db.sql`) and ensure `DatabaseConfig` correctly parses `DATABASE_URL` ([ISSUE-002](./ISSUE-002-database-schema-initialization-and-config.md)).
   - Correct Next.js Dockerfile paths and generate lockfile consistency ([ISSUE-004](./ISSUE-004-docker-build-and-packaging-paths.md)).
   - Fix Envoy URLRewrite / FastAPI route prefix conflict ([ISSUE-006](./ISSUE-006-gateway-api-routing-prefix-conflict.md)).

2. **Shared LiteLLM Gateway Integration**:
   - Strip dead `anthropic` dependency and point the OpenAI-compatible client directly to `LITELLM_BASE_URL` with `LITELLM_API_KEY` ([ISSUE-001](./ISSUE-001-ai-gateway-integration-gap.md)).
   - Implement canonical alias usage (`chat-default`) and robust fallback to `SimplePlanner` (`AI_SIMPLE_FALLBACK=true`).
   - Create local `prompts/` directory with versioned templates, `golden.jsonl`, and `eval.py` test suite (**SAI-05**).

3. **Full-Stack Orchestration**:
   - Upgrade `compose.yaml` into a comprehensive developer stack with web, planner, redpanda, and platform mock ([ISSUE-003](./ISSUE-003-incomplete-docker-compose-specification.md)).
   - Wire `masir-web` to live backend endpoints via typed `openapi-fetch` client ([ISSUE-005](./ISSUE-005-frontend-mock-data-and-missing-api-client.md)).
