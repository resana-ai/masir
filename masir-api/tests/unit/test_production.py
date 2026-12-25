"""Production refuses unsafe settings; requests have a size limit; logs hold no private address."""

import logging
from collections.abc import AsyncIterator

import httpx
import pytest
from fastapi import FastAPI, Request

from masir_api import errors
from masir_api.http_guard import Guard
from masir_api.production import start

GOOD = {
    "ENVIRONMENT": "production",
    "DATABASE_URL": "postgresql://masir:a-real-password@db:5432/masir",
    "CORE_ISSUER": "https://core.example.test",
    "CORE_API_URL": "http://core:8000",
    "CORE_CLIENT_SECRET": "x" * 32,
    "KAFKA_BOOTSTRAP": "kafka:9092",
    "MASIR_WEB_URL": "https://masir.example.test",
    "MASIR_API_URL": "https://masir.example.test",
    "LOG_LEVEL": "INFO",
}


@pytest.fixture
def production(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    for name, value in GOOD.items():
        monkeypatch.setenv(name, value)
    return monkeypatch


def test_good_settings_start(production: pytest.MonkeyPatch) -> None:
    start()


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("DATABASE_URL", "postgresql://masir:masir@db:5432/masir"),
        ("DATABASE_URL", "not an address"),
        ("CORE_ISSUER", "http://localhost:8080"),
        ("MASIR_WEB_URL", "http://localhost:3350"),
        ("MASIR_API_URL", ""),
        ("CORE_API_URL", ""),
        ("CORE_CLIENT_SECRET", "masir-api-dev-secret"),
        ("KAFKA_BOOTSTRAP", ""),
        ("LOG_LEVEL", "DEBUG"),
    ],
)
def test_production_names_what_is_wrong(production: pytest.MonkeyPatch, name: str, value: str) -> None:
    production.setenv(name, value)
    with pytest.raises(SystemExit) as refused:
        start()
    assert str(refused.value) == f"Not fit for production, set: {name}"


def _app() -> FastAPI:
    app = FastAPI()
    errors.install(app)
    app.add_middleware(Guard, limit=10)

    @app.post("/echo")
    async def echo(request: Request) -> int:
        return len(await request.body())

    @app.get("/private/{token}")
    async def broken(token: str) -> None:
        raise RuntimeError("broken")

    return app


async def test_a_large_request_is_refused_with_or_without_its_length() -> None:
    async def parts() -> AsyncIterator[bytes]:
        for _ in range(5):
            yield b"12345"

    async with httpx.AsyncClient(transport=httpx.ASGITransport(_app()), base_url="http://test") as client:
        fits = await client.post("/echo", content=b"12345")
        assert (fits.json(), fits.headers["x-content-type-options"], fits.headers["cache-control"]) == (5, "nosniff", "no-store")
        assert (await client.post("/echo", content=b"1" * 11)).status_code == 413
        assert (await client.post("/echo", content=parts())).status_code == 413


async def test_the_log_of_a_crash_names_the_route_and_not_the_private_link(caplog: pytest.LogCaptureFixture) -> None:
    transport = httpx.ASGITransport(_app(), raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        with caplog.at_level(logging.ERROR):
            assert (await client.get("/private/abc123")).status_code == 500
    assert "/private/{token}" in caplog.text
    assert "abc123" not in caplog.text
