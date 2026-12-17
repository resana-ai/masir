"""Core ends a tool call after 30 seconds, and a model can take longer.

The work goes on after the tool has answered "working". The same call again finds the same work, whichever replica
it reaches, so it is done and counted once. A result is given again for a minute after it was told; after that the
same words start new work.

Core also ends other calls that take too long, and its next try carries the same ``Idempotency-Key``. ``once`` keeps
the first answer under that key, so a change is made one time.
"""

import asyncio
import functools
import hashlib
import inspect
import json
import logging
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from pydantic_core import to_jsonable_python
from sqlalchemy import and_, delete, or_, select, update
from sqlalchemy.dialects.postgresql import insert

from masir_api.database import session_scope
from masir_api.models import ToolCall

logger = logging.getLogger(__name__)

WAIT_SECONDS = 20.0
LOOK_AGAIN = 0.5
NOTHING_YET = frozenset({"needs_person", "pending_approval", "without_ai", "working"})  # not a result
LOST = timedelta(minutes=5)  # no work takes so long: the process that did it has ended
KEPT = timedelta(minutes=15)  # nobody came back for it
AGAIN = timedelta(minutes=1)
WORKING = 202  # with the seconds since the work started: Core ends a run whose calls bring the same answer

Answer = tuple[int, Any]
_running: set[asyncio.Task[Any]] = set()


def key_of(tool: str, given: Any, org_id: str | None) -> str:
    said = json.dumps([tool, org_id, given], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(said.encode()).hexdigest()


async def _claim(user_id: str, key: str, *, keep: bool = False) -> bool:
    """True for the one call that has to do the work. With ``keep`` a result is never made again."""
    now = datetime.now(UTC)
    fresh = {"started_at": now, "status": None, "answer": None, "told_at": None}
    over = and_(ToolCall.status.is_(None), ToolCall.started_at < now - LOST)
    if not keep:
        over = or_(
            over,
            and_(ToolCall.status.is_not(None), ToolCall.started_at < now - KEPT),
            ToolCall.told_at < now - AGAIN,
        )
    row = insert(ToolCall).values(user_id=user_id, key=key, **fresh)
    async with session_scope() as session:
        mine = await session.scalar(
            row.on_conflict_do_update(index_elements=[ToolCall.user_id, ToolCall.key], set_=fresh, where=over).returning(
                ToolCall.key
            )
        )
        await session.commit()
    return mine is not None


async def _finish(user_id: str, key: str, work: Callable[[], Awaitable[Answer]]) -> None:
    try:
        status, answer = await work()
    except Exception:
        logger.exception("a tool call failed after it had started")
        status, answer = 503, {"type": "unavailable", "detail": "Masir did not answer"}
    async with session_scope() as session:  # changes nothing when the person has deleted their data meanwhile
        mine = and_(ToolCall.user_id == user_id, ToolCall.key == key)
        await session.execute(update(ToolCall).where(mine).values(status=status, answer=answer))
        await session.commit()


async def _look(user_id: str, key: str) -> Answer:
    async with session_scope() as session:
        row = await session.get(ToolCall, (user_id, key))
        if row is None:
            return 503, {"type": "unavailable", "detail": "This was not finished"}
        if row.status is None:
            return WORKING, round((datetime.now(UTC) - row.started_at).total_seconds())
        found = row.status, row.answer
        if row.status >= 400:  # told once; the next try is a new one
            await session.execute(delete(ToolCall).where(ToolCall.user_id == user_id, ToolCall.key == key))
        elif row.told_at is None:
            row.told_at = datetime.now(UTC)
        await session.commit()
        return found


async def in_time(user_id: str, key: str, work: Callable[[], Awaitable[Answer]]) -> Answer:
    """The status and body of the work, or ``WORKING`` while it still runs."""
    until = time.monotonic() + WAIT_SECONDS
    if await _claim(user_id, key):
        task = asyncio.create_task(_finish(user_id, key, work))
        _running.add(task)
        task.add_done_callback(_running.discard)
        await asyncio.wait({task}, timeout=WAIT_SECONDS)
    while (found := await _look(user_id, key))[0] == WORKING and time.monotonic() < until:
        await asyncio.sleep(LOOK_AGAIN)
    return found


async def _keep(user_id: str, key: str, work: Callable[[], Awaitable[dict[str, Any]]]) -> dict[str, Any]:
    mine = and_(ToolCall.user_id == user_id, ToolCall.key == key)
    done = False
    try:
        answer: dict[str, Any] = to_jsonable_python(await work())
        done = answer.get("status") not in NOTHING_YET
    finally:
        async with session_scope() as session:  # what changed nothing may be tried again
            values = {"status": 200, "answer": answer} if done else {}
            await session.execute(update(ToolCall).where(mine).values(**values) if done else delete(ToolCall).where(mine))
            await session.commit()
    return answer


async def once(user_id: str, key: str, work: Callable[[], Awaitable[dict[str, Any]]]) -> dict[str, Any]:
    """The answer of the first call with this key, also while that one still runs."""
    until = time.monotonic() + LOST.total_seconds()
    while time.monotonic() < until:
        if await _claim(user_id, key, keep=True):
            task = asyncio.create_task(_keep(user_id, key, work))
            _running.add(task)
            task.add_done_callback(_running.discard)
            return await asyncio.shield(task)  # it ends even when the caller has gone
        async with session_scope() as session:
            found = (
                await session.execute(
                    select(ToolCall.status, ToolCall.answer).where(ToolCall.user_id == user_id, ToolCall.key == key)
                )
            ).first()
        if found is not None and found[0] is not None:
            return dict(found[1])
        await asyncio.sleep(LOOK_AGAIN)
    raise ToolError("unavailable: it is not known whether this was done. Read the list before trying again")


def once_each(name: str, tool: Callable[..., Any], sign_in: Callable[[Any], Awaitable[Any]]) -> Callable[..., Any]:
    """``tool``, done one time for each ``Idempotency-Key`` of the same person with the same input."""

    @functools.wraps(tool)
    async def call(ctx: Context, **given: Any) -> Any:
        request = ctx.request_context.request
        header = request.headers.get("idempotency-key") if request is not None else None
        if not header:
            return await tool(ctx, **given)
        person = await sign_in(ctx)
        key = key_of(name, [header, to_jsonable_python(given)], person.org_id)
        return await once(person.sub, key, lambda: tool(ctx, **given))

    call.__annotations__ = tool.__annotations__
    call.__signature__ = inspect.signature(tool)  # type: ignore[attr-defined]
    return call


def answers_first(app: Any) -> httpx.ASGITransport:
    """Calls the app in this process and returns with its answer, while the route's background work goes on."""

    async def until_answered(scope: Any, receive: Any, send: Any) -> None:
        answered = asyncio.Event()

        async def tell(message: Any) -> None:
            await send(message)
            if message["type"] == "http.response.body" and not message.get("more_body"):
                answered.set()

        task = asyncio.create_task(app(scope, receive, tell))
        _running.add(task)
        task.add_done_callback(_running.discard)
        told = asyncio.create_task(answered.wait())
        try:
            await asyncio.wait({task, told}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            told.cancel()
        if task.done():
            task.result()

    return httpx.ASGITransport(app=until_answered, raise_app_exceptions=False)
