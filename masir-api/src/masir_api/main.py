"""Masir API: career goals, skill gaps, learning roadmaps and weekly plans."""

import os
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import PlainTextResponse

from masir_api import __version__, errors, metrics
from masir_api.core import get_core
from masir_api.database import close_db, database_ready, init_db, session_scope
from masir_api.http_guard import Guard
from masir_api.mcp import build_mcp
from masir_api.mcp import router as mcp_metadata_router
from masir_api.production import in_production, start
from masir_api.routes import (
    adapt,
    courses,
    goals,
    library,
    me,
    ops,
    org,
    privacy,
    readiness,
    resources,
    review,
    roadmaps,
    roles,
    settings,
    skills,
    study_groups,
    subscription,
    weekly,
)


def create_app() -> FastAPI:
    start()
    server, mcp_app = build_mcp()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        init_db()
        get_core()
        async with server.session_manager.run():
            yield
        await get_core().aclose()
        await close_db()

    app = FastAPI(
        title="Masir API",
        description="Market data that says how much it knows, and learning roadmaps made for one person.",
        version=__version__,
        root_path=os.getenv("ROOT_PATH", ""),
        lifespan=lifespan,
        docs_url=None if in_production() else "/docs",
        redoc_url=None,
    )
    errors.install(app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[os.environ.get("MASIR_WEB_URL", "http://localhost:3350").rstrip("/")],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Resana-Org"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    app.add_middleware(Guard)

    @app.middleware("http")
    async def adapt_gateway_prefix(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """The Kubernetes gateway forwards ``/api/v1/...`` as ``/v1/...`` (issue 006)."""
        path = request.scope.get("path", "")
        if path.startswith("/v1/"):
            request.scope["path"] = "/api" + path
        return await call_next(request)

    for module in (
        roles,
        skills,
        goals,
        readiness,
        roadmaps,
        weekly,
        adapt,
        resources,
        review,
        courses,
        library,
        settings,
        me,
        privacy,
        subscription,
        org,
        ops,
        study_groups,
    ):
        app.include_router(module.router)
    app.include_router(mcp_metadata_router)
    app.mount("/mcp", mcp_app)

    @app.get("/livez", tags=["health"], include_in_schema=False)
    async def livez() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", tags=["health"], include_in_schema=False)
    async def readyz(response: Response) -> dict[str, str]:
        if await database_ready():
            return {"status": "ok"}
        response.status_code = 503
        return {"status": "unavailable"}

    @app.get("/metrics", include_in_schema=False)
    async def prometheus() -> PlainTextResponse:
        """Numbers only. The public route does not lead here, see the chart's ``httproute.yaml``."""
        async with session_scope() as session:
            return PlainTextResponse(await metrics.numbers(session), media_type="text/plain; version=0.0.4")

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "healthy", "service": "masir-api", "version": __version__}

    @app.get("/", tags=["root"])
    async def root() -> dict[str, str]:
        return {"message": "Masir API", "version": __version__, "health_url": "/health"}

    return app


app = create_app()
