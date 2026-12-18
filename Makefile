.PHONY: dev seed test e2e lint docs build compose-up compose-down help

help:
	@echo "Masir Standard Development Lifecycle:"
	@echo "  make dev          - Run Masir next to a running Resana Core"
	@echo "  make seed         - Load the role and resource catalogue"
	@echo "  make test         - Run full test suite (Python + TS)"
	@echo "  make lint         - Run linters and type checkers"
	@echo "  make e2e          - Run Playwright against a running Core, API and web"
	@echo "  make docs         - Refresh the API contract, web types and reference"
	@echo "  make build        - Build container images via docker-bake"
	@echo "  make compose-up   - Start local services in background"
	@echo "  make compose-down - Stop local services"

dev:
	docker compose -f compose.yaml up --build

seed:
	docker compose -f compose.yaml run --rm seed

# TEST_DATABASE_URL names an empty PostgreSQL database; without it a container is started.
test:
	uv run python -m pytest -q
	pnpm test

lint:
	uv run python -m ruff check .
	uv run python -m mypy masir-api/src masir-planner/src
	pnpm lint
	pnpm typecheck

e2e:
	pnpm e2e

# The API contract, the web app's types and the reference page, from the code.
docs:
	cd masir-api && uv run python -c "import json; from masir_api.main import app; open('../docs/api/openapi.json', 'w').write(json.dumps(app.openapi(), ensure_ascii=False, indent=2) + chr(10))"
	pnpm --filter ./masir-web api:types
	pnpm --filter ./masir-web reference

build:
	docker buildx bake --file docker-bake.hcl default

compose-up:
	docker compose -f compose.yaml up -d

compose-down:
	docker compose -f compose.yaml down
