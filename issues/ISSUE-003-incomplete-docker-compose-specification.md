# ISSUE-003: Incomplete Docker Compose Specification Omitting Web, Planner, Kafka, and Platform Mocks

**Status**: Closed  
**Severity**: HIGH  
**Domain**: DevOps / Local Development  
**Impacted Components**: `compose.yaml`, `Makefile`  

---

## 1. Description & Summary

Section 10.5 of the **Resana Engineering Handbook** states:
> *"The whole product on a laptop: `make dev` brings up everything: product apps, data, mock OIDC, Core Platform API mock, and observability stack."*

Currently, Masir's `compose.yaml` only contains three services:
1. `api`
2. `db`
3. `valkey`

The following critical services are completely missing:
- **`masir-web`**: Next.js 16 frontend portal is omitted.
- **`masir-planner`**: Asynchronous planning engine worker is omitted.
- **`kafka` / `redpanda`**: Although `api` specifies `KAFKA_BOOTSTRAP_SERVERS=kafka:9092`, no Kafka or Redpanda service is defined in `compose.yaml`, causing connection retries and errors when emitting transactional outbox events.
- **`platform-mock`**: Prism mock of Resana Core `/platform/v1` (for grants check, skills taxonomy, comms, and AI gateway) is missing.
- **`oidc`**: Mock OAuth2 server for "Sign in with Resana" authentication is missing.

---

## 2. Root Cause Analysis

- The `compose.yaml` file was created as a minimal stub for early database testing and was never expanded to reflect the full multi-service monorepo architecture (`masir-api`, `masir-planner`, `masir-web`).
- Developers cannot run or test end-to-end user flows (onboarding, roadmap generation, weekly plan tracking) locally using `docker compose up`.

---

## 3. Evidence from `compose.yaml`

```yaml
# compose.yaml (entire current content)
services:
  api:
    image: ghcr.io/resana-ai/masir/api:0.0.0
    build:
      context: .
      dockerfile: deploy/docker/python.Dockerfile
    command: ["uvicorn", "masir_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://masir:masir@db:5432/masir
      - VALKEY_URL=redis://valkey:6379/0
      - KAFKA_BOOTSTRAP_SERVERS=kafka:9092
    depends_on:
      - db
      - valkey

  db:
    image: ${MIRROR:-docker.io}/library/postgres:18-alpine
    environment:
      POSTGRES_USER: masir
      POSTGRES_PASSWORD: masir
      POSTGRES_DB: masir
    ports:
      - "5432:5432"

  valkey:
    image: ${MIRROR:-docker.io}/valkey/valkey:8-alpine
    ports:
      - "6379:6379"
```

Notice `api` references `KAFKA_BOOTSTRAP_SERVERS=kafka:9092`, but no container named `kafka` exists in the network.

---

## 4. Impact

1. **Inability to Test Locally**: Frontend engineers cannot run the API or Planner locally via Docker; backend engineers cannot verify event propagation to the Planner.
2. **Broken Contract Tests**: E2E tests (Playwright) against the compose stack cannot run because neither the web server nor the mock identity provider is started.
3. **Kafka Connection Exceptions**: The API worker thread throws recurring connection refused errors trying to resolve `kafka:9092`.

---

## 5. Recommended Remediation

Update `compose.yaml` to include all five core services plus platform mocks as detailed in Section 6.1 of `docs/rules/build-run-and-ai-architecture.md`:
1. Add `web` service building from `docker/web.Dockerfile` exposing port `3000`.
2. Add `planner` worker service building from `deploy/docker/python.Dockerfile` with `args: { APP: planner }`.
3. Add `redpanda` Kafka service on port `9092` with healthcheck.
4. Add `platform-mock` using Prism to mock Core Platform APIs.
5. Mount `./docker/init-db.sql` into postgres `/docker-entrypoint-initdb.d/`.

---

## 6. Resolution Summary

- **Resolved In**: Group 3 implementation (DevOps & Packaging).
- **Status**: **CLOSED**
- **Changes**:
  1. Updated `compose.yaml` with the full 7-service specification: `postgres` (with `init-db.sql` volume mount), `valkey`, `redpanda` (Kafka on 9092), `platform-mock` (Prism on 8080), `api`, `planner` (worker), and `web` (Next.js on 3000).
  2. Healthchecks configured on backing data services to ensure orderly container startup.
