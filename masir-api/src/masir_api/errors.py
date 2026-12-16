"""RFC 9457 problems. ``type`` is ``https://masir.resana.ai/problems/<slug>``."""

import logging
from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from masir_api.core_client import CoreError

logger = logging.getLogger(__name__)
BASE = "https://masir.resana.ai/problems"


class Problem(Exception):
    def __init__(self, status: int, slug: str, detail: str, **extra: Any) -> None:
        super().__init__(detail)
        self.status, self.slug, self.detail, self.extra = status, slug, detail, extra


def not_found(what: str) -> Problem:
    """The same answer for a missing row and for somebody else's."""
    return Problem(404, f"{what}-not-found", f"{what} not found")


def core_problem(exc: CoreError) -> Problem:
    """Core's refusal in the caller's terms; an outage is 503, never a guess."""
    if exc.status in {400, 401} or exc.status >= 500:
        return Problem(503, "core-unavailable", "Resana Core is unavailable, please try again shortly")
    return Problem(exc.status, "core-refused", exc.detail)


def _response(
    request: Request, status: int, slug: str, detail: Any, extra: dict[str, Any], headers: Mapping[str, str] | None = None
) -> JSONResponse:
    body = {
        "type": f"{BASE}/{slug}",
        "title": slug.replace("-", " ").capitalize(),
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        **extra,
    }
    all_headers = dict(headers or {})
    if status in {429, 503}:
        all_headers.setdefault("Retry-After", "60" if status == 429 else "30")
    return JSONResponse(jsonable_encoder(body), status, headers=all_headers, media_type="application/problem+json")


def install(app: FastAPI) -> None:
    @app.exception_handler(Problem)
    async def on_problem(request: Request, exc: Problem) -> JSONResponse:
        return _response(request, exc.status, exc.slug, exc.detail, exc.extra)

    @app.exception_handler(CoreError)
    async def on_core(request: Request, exc: CoreError) -> JSONResponse:
        problem = core_problem(exc)
        return _response(request, problem.status, problem.slug, problem.detail, {})

    @app.exception_handler(StarletteHTTPException)
    async def on_http(request: Request, exc: HTTPException) -> JSONResponse:
        slug = {401: "unauthenticated", 403: "forbidden", 404: "not-found", 503: "unavailable"}.get(
            exc.status_code, f"http-{exc.status_code}"
        )
        return _response(request, exc.status_code, slug, exc.detail, {}, exc.headers)

    @app.exception_handler(RequestValidationError)
    async def on_invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        return _response(request, 422, "validation-error", "The request is not valid", {"errors": errors})

    @app.exception_handler(Exception)
    async def on_crash(request: Request, exc: Exception) -> JSONResponse:
        route = getattr(request.scope.get("route"), "path", "an unknown route")  # the address itself may hold a private link
        logger.error("unhandled error on %s", route, exc_info=exc)
        return _response(request, 500, "internal-error", "An unexpected error occurred", {})
