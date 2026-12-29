# ISSUE-002: Database Schema Initialization Failure & Connection Configuration Ignored

**Status**: Closed  
**Severity**: CRITICAL  
**Domain**: Backend / Database  
**Impacted Components**: `masir-api/src/masir_api/database.py`, `compose.yaml`, `docker/init-db.sql`, `masir-api/alembic`  

---

## 1. Description & Summary

When running the application with a clean PostgreSQL instance (such as through Docker Compose), `masir-api` crashes during startup with:
```
RuntimeError: Missing required schemas: ['api', 'catalog', 'planner']
```

This occurs due to a combination of three defects:
1. `masir-api` defines three separate schemas (`api`, `planner`, `catalog`) on its declarative bases and performs a startup check verifying their existence. If missing, it immediately raises a fatal `RuntimeError`.
2. The initialization script `docker/init-db.sql` that creates these schemas is never mounted or executed in `compose.yaml`.
3. `docker/init-db.sql` contains a syntax/reference bug: line 14 executes `ALTER DATABASE masir_test SET search_path ...`, but the application database is named `masir`, which causes the SQL script to fail if executed against a standard database.
4. `DatabaseConfig.from_env()` reads only individual environment variables (`POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`) and completely ignores the standard `DATABASE_URL` environment variable passed by Docker Compose.

---

## 2. Root Cause Analysis

### A. Missing Schema Verification Crash
In `masir-api/src/masir_api/database.py`:
```python
async def _verify_schemas(self) -> None:
    required_schemas = ["api", "planner", "catalog"]
    async with self._engine.begin() as conn:
        result = await conn.execute(
            text("SELECT schema_name FROM information_schema.schemata WHERE schema_name = ANY(:schemas)"),
            {"schemas": required_schemas}
        )
        existing_schemas = {row[0] for row in result}
        missing_schemas = set(required_schemas) - existing_schemas
        if missing_schemas:
            raise RuntimeError(f"Missing required schemas: {sorted(missing_schemas)}")
```
Because PostgreSQL only creates the `public` schema by default, starting `masir-api` without running explicit DDL crashes the process.

### B. Bug in `docker/init-db.sql`:
```sql
-- docker/init-db.sql (line 14)
ALTER DATABASE masir_test SET search_path TO api, planner, catalog, public;
```
If executed against `POSTGRES_DB=masir`, PostgreSQL throws `ERROR: database "masir_test" does not exist`.

### C. `DATABASE_URL` Disregarded in `DatabaseConfig.from_env()`:
In `compose.yaml`:
```yaml
environment:
  - DATABASE_URL=postgresql+asyncpg://masir:masir@db:5432/masir
```
In `masir-api/src/masir_api/database.py`:
```python
@classmethod
def from_env(cls) -> "DatabaseConfig":
    import os
    return cls(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "masir"),
        username=os.getenv("POSTGRES_USER", "masir_user"),
        password=os.getenv("POSTGRES_PASSWORD", "masir_pass"),
        ...
    )
```
Notice `DatabaseConfig.from_env()` does not parse `DATABASE_URL`. Because `POSTGRES_HOST` is not set in `compose.yaml`, it defaults to `localhost` with user `masir_user`. The container attempts to connect to `localhost:5432` rather than `db:5432`, failing immediately with connection refused.

---

## 3. Impact

- Anyone following the quickstart instructions or executing `docker compose up` faces an immediate crash loop.
- Alembic migrations cannot run because only `add_rls_policies.py` is present, while the baseline schema creation DDL is missing from Alembic versions.

---

## 4. Recommended Remediation

1. **Fix `DatabaseConfig.from_env()`**:
   - Add parsing for `DATABASE_URL`:
   ```python
   db_url = os.getenv("DATABASE_URL")
   if db_url:
       # parse using make_url from sqlalchemy.engine.url
       url = make_url(db_url)
       return cls(
           host=url.host or "localhost",
           port=url.port or 5432,
           database=url.database or "masir",
           username=url.username or "masir",
           password=url.password or "masir",
       )
   ```
2. **Mount `init-db.sql` in `compose.yaml`**:
   - Mount `./docker/init-db.sql` to `/docker-entrypoint-initdb.d/init-db.sql:ro` on the postgres service.
3. **Correct Database Name in `init-db.sql`**:
   - Change `masir_test` to `masir` or use a generic session command `ALTER DATABASE CURRENT SET search_path ...`.
4. **Auto-Create Schemas if Missing in Dev**:
   - In `_verify_schemas()`, when `DEBUG=True` or `ENV=dev`, automatically issue `CREATE SCHEMA IF NOT EXISTS` instead of throwing a fatal exception.

---

## 5. Resolution Summary

- **Resolved In**: Group 2 implementation (Backend Database & Routing Prefix).
- **Status**: **CLOSED**
- **Changes**:
  1. `DatabaseConfig.from_env()` now parses `DATABASE_URL` via SQLAlchemy `make_url` with fallback to individual env vars.
  2. `_verify_schemas()` automatically issues `CREATE SCHEMA IF NOT EXISTS` when running in dev/test/local environments, preventing fatal crashes.
  3. `docker/init-db.sql` updated to safely apply default search paths across both `masir` and `masir_test` environments.
- **Verification**: Verified via `test_routing_prefix.py::test_database_config_parses_database_url` and full test suite.
