"""Reads the events Masir declared: ``python -m masir_api.workers.consumer``.

The offset moves on only after an event was handled. While Core or the database is away the process tries again and
then stops, so nothing is lost. An event that can never be handled is passed over with a record of why, so that it
does not hold up everybody else. A data request is never passed over: it stays open and is tried again every minute,
with an alarm in the log, until it is done.
"""

import asyncio
import logging
import time
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from masir_api.core import get_core
from masir_api.database import close_db, session_scope
from masir_api.events import loads
from masir_api.events.handlers import HANDLERS, TOPICS, handle
from masir_api.models import ProcessedEvent
from masir_api.workers.refusals import lasting
from masir_api.workers.runner import kafka_bootstrap, run, stopping

logger = logging.getLogger(__name__)
ATTEMPTS = 6
AGAIN = 60.0
DATA_REQUESTS = {"core.dsr.requested", "core.user.deleted"}


async def passed_over(event: dict[str, Any], exc: Exception) -> None:
    """Write down why, and keep a data request open."""
    is_open = event["type"] in DATA_REQUESTS
    if is_open:
        logger.error("ALARM data request %s stays open: %r", event["id"], exc)
    else:
        logger.error("passed over %s %s: %r", event["type"], event["id"], exc)
    async with session_scope() as session:
        await session.execute(
            insert(ProcessedEvent)
            .values(
                event_id=event["id"], type=event["type"], open_event=event if is_open else None, last_error=repr(exc)
            )
            .on_conflict_do_nothing()
        )
        await session.commit()


async def finish_open() -> int:
    """Try the open data requests again, each on its own."""
    async with session_scope() as session:
        waiting = select(ProcessedEvent.event_id).where(ProcessedEvent.open_event.is_not(None))
        ids = (await session.scalars(waiting.order_by(ProcessedEvent.processed_at))).all()
    done = 0
    for event_id in ids:
        try:
            async with session_scope() as session:
                row = await session.get(ProcessedEvent, event_id, with_for_update=True)
                if row is None or row.open_event is None:
                    continue
                event = row.open_event
                row.open_event, row.last_error = None, None
                await HANDLERS[event["type"]](session, event.get("data") or {})
                await session.commit()
        except Exception as exc:
            logger.error("ALARM data request %s is still open: %r", event_id, exc)
        else:
            done += 1
            logger.info("data request %s is done", event_id)
    return done


async def process(raw: bytes, *, attempts: int = ATTEMPTS, pause: float = 1.0) -> bool:
    try:
        event = loads(raw)
    except ValueError:
        logger.error("skipped a message that is not a CloudEvent")
        return False
    for attempt in range(1, attempts + 1):
        try:
            return await handle(event)
        except Exception as exc:
            if lasting(exc) and (attempt > 1 or not isinstance(exc, IntegrityError)):  # that one may be a race
                await passed_over(event, exc)
                return False
            logger.exception("%s %s failed, attempt %s", event["type"], event["id"], attempt)
            if attempt == attempts:
                raise
            await asyncio.sleep(pause * 2 ** (attempt - 1))
    return False


async def main() -> None:
    bootstrap = kafka_bootstrap("consumer")
    if bootstrap is None:
        return
    from aiokafka import AIOKafkaConsumer

    consumer = AIOKafkaConsumer(
        *TOPICS,
        bootstrap_servers=bootstrap,
        group_id="masir-api",
        enable_auto_commit=False,
        auto_offset_reset="earliest",
    )
    await consumer.start()
    stop = stopping()
    due = 0.0
    try:
        while not stop.is_set():
            if time.monotonic() >= due:
                due = time.monotonic() + AGAIN
                await finish_open()
            batch = await consumer.getmany(timeout_ms=500, max_records=50)
            for records in batch.values():
                for record in records:
                    await process(record.value or b"")
            if batch:
                await consumer.commit()
    finally:
        await consumer.stop()
        await get_core().aclose()
        await close_db()


if __name__ == "__main__":
    run(main)
