"""Limits the size of a request and sets the headers every answer needs."""

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

BODY = 5 * 1024 * 1024  # a calendar file of a million characters, which Persian text and JSON make larger


class _TooLarge(Exception):
    pass


class Guard:
    def __init__(self, app: ASGIApp, limit: int = BODY) -> None:
        self.app, self.limit = app, limit

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        declared = Headers(scope=scope).get("content-length", "0")
        read = 0
        over = declared.isdigit() and int(declared) > self.limit
        started = False

        async def counted() -> Message:
            nonlocal read, over
            message = await receive()
            read += len(message.get("body", b""))
            if read > self.limit:  # a body without a length, or one longer than it said
                over = True
                raise _TooLarge
            return message

        async def guarded(message: Message) -> None:
            nonlocal started
            if over and not started:  # the app may turn the error into an answer of its own; 413 below is the answer
                return
            if message["type"] == "http.response.start":
                started = True
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers.setdefault("Cache-Control", "no-store")
            await send(message)

        if not over:
            try:
                await self.app(scope, counted, guarded)
            except _TooLarge:
                if started:
                    raise
        if over and not started:
            body = {
                "type": "https://masir.resana.ai/problems/too-large",
                "title": "Too large",
                "status": 413,
                "detail": "The request is too large",
            }
            await JSONResponse(body, 413, media_type="application/problem+json")(scope, receive, send)
