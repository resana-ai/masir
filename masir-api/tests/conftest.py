"""Real PostgreSQL built by the migrations, tokens signed with a throwaway key, and Core behind httpx's mock
transport. ``TEST_DATABASE_URL`` names an empty database; without it a container is started."""

import asyncio
import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import httpx
import pytest
from alembic.config import Config
from sqlalchemy import text

from alembic import command
from masir_api import core_auth, core_client
from masir_api.core import MasirCore
from masir_api.database import ApiBase, close_db, init_db, session_scope
from masir_api.main import create_app
from tests.support import PUBLIC_KEY, Catalogue, FakeCore, seed_catalogue

os.environ.pop("DATABASE_URL", None)


@pytest.fixture(scope="session")
def database() -> Iterator[str]:
    if url := os.environ.get("TEST_DATABASE_URL"):
        yield _migrated(url)
        return
    from testcontainers.postgres import PostgresContainer

    with PostgresContainer("postgres:17-alpine") as container:
        yield _migrated(container.get_connection_url())


def _migrated(url: str) -> str:
    os.environ["DATABASE_URL"] = url
    config = Config(Path(__file__).parents[1] / "alembic.ini")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    del os.environ["DATABASE_URL"]
    return url


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORE_ISSUER", "https://core.test")
    monkeypatch.setenv("CORE_API_URL", "https://core.test")
    monkeypatch.setenv("CORE_CLIENT_SECRET", "test-only")
    monkeypatch.setenv("MASIR_WEB_URL", "https://masir.test")
    monkeypatch.setenv("MASIR_API_URL", "http://localhost")
    monkeypatch.delenv("KAFKA_BOOTSTRAP", raising=False)
    monkeypatch.delenv("RESANA_JOBS_URL", raising=False)
    monkeypatch.setattr(core_auth, "signing_key", lambda token: PUBLIC_KEY)


@pytest.fixture
async def db(database: str, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[None]:
    monkeypatch.setenv("DATABASE_URL", database)
    await close_db()
    init_db(pooled=False)
    async with session_scope() as session:
        tables = ", ".join(f"api.{table.name}" for table in ApiBase.metadata.sorted_tables)
        await session.execute(text(f"TRUNCATE {tables} CASCADE"))
        await session.commit()
    yield
    await close_db()


@pytest.fixture
def core(monkeypatch: pytest.MonkeyPatch) -> FakeCore:
    fake = FakeCore()
    monkeypatch.setattr(core_client, "_client", MasirCore(httpx.MockTransport(fake)))
    return fake


@pytest.fixture
async def catalogue(db: None) -> Catalogue:
    return await seed_catalogue()


@pytest.fixture
async def client(db: None, core: FakeCore) -> AsyncIterator[httpx.AsyncClient]:
    app = create_app()
    started, stop = asyncio.Event(), asyncio.Event()

    async def serve() -> None:  # one task: the MCP task group must be left where it was entered
        async with app.router.lifespan_context(app):
            started.set()
            await stop.wait()

    server = asyncio.create_task(serve())
    await started.wait()
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as http:
        yield http
    stop.set()
    await server
