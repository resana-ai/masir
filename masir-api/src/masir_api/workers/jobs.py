"""Background work without Kafka: ``python -m masir_api.workers.jobs``.

Roadmaps whose request process stopped, audit entries for Core, reminders, daily market figures,
course sources and clean-up of old technical rows.
"""

import asyncio
import contextlib
import logging
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete

from masir_api.core import get_core
from masir_api.database import close_db, session_scope
from masir_api.models import OutboxEvent, ProcessedEvent, RequestCount, RoadmapJob, ToolCall
from masir_api.services import labour_service
from masir_api.services.course_sync import sync_due
from masir_api.services.market_service import refresh_stale
from masir_api.services.rate_limit import this_minute
from masir_api.services.roadmap_service import run_job
from masir_api.sources.http import Refused
from masir_api.workers.nudge_worker import tick
from masir_api.workers.relay import send_audits, send_withdrawals
from masir_api.workers.runner import run, stopping

logger = logging.getLogger(__name__)

ROADMAP_POLL = 5.0
COURSE_POLL = 15.0
KEEP_SENT = timedelta(days=30)
KEEP_PROCESSED = timedelta(days=90)


async def remind() -> None:
    async with session_scope() as session:
        if sent := await tick(session):
            logger.info("%s reminders sent", sent)


async def refresh_demand() -> None:
    async with session_scope() as session:
        if count := await refresh_stale(session):
            logger.info("market figures of %s roles read again", count)


async def refresh_labour() -> None:
    try:
        if await labour_service.refresh():
            logger.info("official labour figures read")
    except Refused as refused:
        logger.warning("official labour figures: %s", refused)


async def clean_up() -> None:
    now = datetime.now(UTC)
    async with session_scope() as session:
        await session.execute(delete(OutboxEvent).where(OutboxEvent.published_at < now - KEEP_SENT))
        await session.execute(
            delete(ProcessedEvent).where(
                ProcessedEvent.processed_at < now - KEEP_PROCESSED, ProcessedEvent.open_event.is_(None)
            )
        )
        await session.execute(
            delete(RoadmapJob).where(
                RoadmapJob.status.in_(["completed", "failed", "cancelled"]), RoadmapJob.updated_at < now - KEEP_SENT
            )
        )
        await session.execute(delete(ToolCall).where(ToolCall.started_at < now - timedelta(days=1)))
        await session.execute(delete(RequestCount).where(RequestCount.minute < this_minute() - 60))
        await session.commit()


SCHEDULE: list[tuple[float, Callable[[], Awaitable[object]]]] = [
    (60, send_audits),
    (60, send_withdrawals),
    (15 * 60, remind),
    (60 * 60, refresh_demand),
    (6 * 60 * 60, refresh_labour),
    (60 * 60, clean_up),
]


async def read_courses(stop: asyncio.Event) -> None:
    """Beside the other work, because one source can take many minutes at one page a second."""
    while not stop.is_set():
        try:
            while not stop.is_set() and await sync_due():
                pass
        except Exception:
            logger.exception("course sources could not be read")
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), COURSE_POLL)


async def main() -> None:
    stop = stopping()
    courses = asyncio.create_task(read_courses(stop))
    due = [0.0] * len(SCHEDULE)
    logger.info("jobs worker started")
    try:
        while not stop.is_set():
            try:
                while not stop.is_set() and await run_job():
                    pass
            except Exception:
                logger.exception("roadmap jobs could not be read")
            for index, (every, work) in enumerate(SCHEDULE):
                if time.monotonic() >= due[index]:
                    due[index] = time.monotonic() + every
                    try:
                        await work()
                    except Exception:
                        logger.exception("%s failed", work.__name__)
            try:
                await asyncio.wait_for(stop.wait(), ROADMAP_POLL)
            except TimeoutError:
                continue
    finally:
        courses.cancel()  # a reading that was cut continues after its lease, with what it already stored
        await asyncio.gather(courses, return_exceptions=True)
        await get_core().aclose()
        await close_db()


if __name__ == "__main__":
    run(main)
