"""The gateway's shortened prefix, the health routes, and the database address."""

import httpx
import pytest

from masir_api.database import database_url


def test_database_url_parses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://myuser:mypass@myhost:5433/mydb")
    url = database_url()
    assert (url.host, url.port, url.database) == ("myhost", 5433, "mydb")
    assert (url.username, url.password) == ("myuser", "mypass")


def test_database_url_from_parts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_HOST", "db")
    monkeypatch.setenv("POSTGRES_PASSWORD", "p@ss/word")
    url = database_url()
    assert (url.drivername, url.host, url.password) == ("postgresql+asyncpg", "db", "p@ss/word")


async def test_gateway_prefix_middleware_rewrites_v1_to_api_v1(client: httpx.AsyncClient) -> None:
    assert (await client.get("/livez")).status_code == 200
    assert (await client.get("/readyz")).status_code == 200
    response = await client.get("/v1/roles")
    assert response.status_code == 200
    assert "roles" in response.json()


async def test_not_ready_without_a_database(monkeypatch: pytest.MonkeyPatch, client: httpx.AsyncClient) -> None:
    async def down() -> bool:
        return False

    from masir_api import main

    monkeypatch.setattr(main, "database_ready", down)
    response = await client.get("/readyz")
    assert (response.status_code, response.json()) == (503, {"status": "unavailable"})
