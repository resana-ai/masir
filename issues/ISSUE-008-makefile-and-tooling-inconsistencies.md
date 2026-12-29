# ISSUE-008: Makefile Missing Standard Lifecycle Targets & Windows `uv run` Trampoline Flaw

**Status**: Closed  
**Severity**: LOW  
**Domain**: Developer Tooling & Ergonomics  
**Impacted Components**: `Makefile`, Root Tooling Scripts  
**Resolution**: Standardized root `Makefile` targets (`dev`, `test`, `lint`, `e2e`, `docs`, `diagrams`, `media`, `build`, `compose-up`, `compose-down`, `help`) per Resana Engineering Handbook Section 5 and replaced direct `uv run <bin>` invocations with robust `uv run python -m <tool>` calls to prevent Windows trampoline resolution failures.  

---

## 1. Description & Summary

Per the **Resana Engineering Handbook** (Section 5):
The `Makefile` serves as the uniform interface across all 17 Resana repositories with standardized targets:
```makefile
.PHONY: dev test e2e lint docs diagrams media
dev:       ## run the full stack locally
lint:      ## lint and type-check everything
test:      ## unit + integration tests
e2e:       ## end-to-end tests against the compose stack
diagrams:  ## render docs/diagrams/*.py into docs/media/
media:     ## screenshots and GIFs from Playwright demo specs
docs: diagrams media
```

Masir's current `Makefile` deviates substantially:
1. `make dev` is absent (named `compose-up`).
2. `make e2e` is absent.
3. `make docs` and `make diagrams` are absent.
4. `make lint` only runs `uv run ruff check .`, omitting frontend linting (`npm run lint`), frontend type checking (`npm run type-check`), and Python static type checking (`mypy`).
5. On Windows developer workstations, running `uv run pytest` directly fails with:
   ```
   error: uv trampoline failed to canonicalize script path
   ```
   Calling `uv run python -m pytest` resolves this issue reliably across all platforms.

---

## 2. Root Cause Analysis

- The `Makefile` was authored as a minimal developer shortcut file rather than conforming to the uniform repository contract outlined in Section 5 of the handbook.
- Windows binary path resolution for `uv` script trampolines requires explicit module invocation (`python -m <tool>`).

---

## 3. Evidence

### Current `Makefile`:
```makefile
.PHONY: help test lint build compose-up compose-down

help:
	@echo "Masir Development Commands:"
	@echo "  make test         - Run test suite"
	@echo "  make lint         - Run linters"
	@echo "  make build        - Build container images via docker-bake"
	@echo "  make compose-up   - Start local services via compose.yaml"
	@echo "  make compose-down - Stop local services"

test:
	uv run pytest

lint:
	uv run ruff check .

build:
	docker buildx bake --file docker-bake.hcl

compose-up:
	docker compose -f compose.yaml up -d

compose-down:
	docker compose -f compose.yaml down
```

---

## 4. Impact

- CI/CD workflows and automated scripts expecting the standard `make test`, `make lint`, and `make dev` interfaces fail or produce incomplete checks.
- Windows contributors experience broken test runs when executing `make test`.

---

## 5. Recommended Remediation

Update `Makefile` to mirror the organizational standard and use `python -m` invocations:
```makefile
.PHONY: dev test e2e lint docs build compose-up compose-down

dev:
	docker compose -f compose.yaml up --build

lint:
	uv run python -m ruff check .
	uv run python -m ruff format --check .
	uv run python -m mypy masir-api/src masir-planner/src
	npm run lint
	npm run type-check

test:
	uv run python -m pytest -q
	npm test

e2e:
	npm run test:e2e

build:
	docker buildx bake --file docker-bake.hcl default

compose-up:
	docker compose -f compose.yaml up -d

compose-down:
	docker compose -f compose.yaml down
```
