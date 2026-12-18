"""Sends committed events to Kafka in order: ``python -m masir_api.workers.relay``.

A row is marked only after the broker took it, so an event may arrive twice but is never lost. ``send_audits``, which
the jobs worker runs, hands the audit entries to Core in the same way.
"""

import asyncio
import json
import logging
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy import select

from masir_api.core import get_core
from masir_api.core_client import CoreError
from masir_api.database import close_db, session_scope
from masir_api.models import OutboxEvent
from masir_api.services.outbox import AUDIT, ERASED_DATA, REFUSED, WITHDRAW
from masir_api.workers.refusals import lasting
from masir_api.workers.runner import kafka_bootstrap, run, stopping

logger = logging.getLogger(__name__)

AWAY = 3  # so many different records in a row were not taken: it is the broker, not the records


class Producer(Protocol):
    async def send_and_wait(
        self, topic: str, *, value: bytes, key: bytes, headers: list[tuple[str, bytes]]
    ) -> object: ...


async def relay_once(producer: Producer, batch: int = 200) -> int:
    """One that can never be sent is set aside. One that was not taken holds back only the later ones of its key."""
    async with session_scope() as session:
        stmt = (
            select(OutboxEvent)
            .where(
                OutboxEvent.topic.not_in((AUDIT, WITHDRAW)),
                OutboxEvent.published_at.is_(None),
                OutboxEvent.set_aside_at.is_(None),
            )
            .order_by(OutboxEvent.created_at, OutboxEvent.id)
            .limit(batch)
            .with_for_update(skip_locked=True)
        )
        sent = failed = 0
        held: set[str] = set()
        # If failed keys fill a whole page, the next unrelated record must still get a turn.
        for _ in range(AWAY):
            page = stmt.where(OutboxEvent.key.not_in(held)) if held else stmt
            rows = (await session.scalars(page)).all()
            for row in rows:
                if row.key in held:
                    continue
                try:
                    await producer.send_and_wait(
                        row.topic,
                        value=json.dumps(row.event, ensure_ascii=False).encode(),
                        key=row.key.encode(),
                        headers=[("content-type", b"application/cloudevents+json")],
                    )
                except Exception as exc:
                    row.last_error = type(exc).__name__
                    if lasting(exc):
                        row.set_aside_at = datetime.now(UTC)
                        logger.error("event %s set aside, it can never be sent: %s", row.id, row.last_error)
                        continue
                    logger.warning("event %s not sent: %s", row.id, row.last_error)
                    held.add(row.key)
                    failed += 1
                    if failed == AWAY:
                        break
                    continue
                row.published_at, row.last_error = datetime.now(UTC), None
                sent, failed = sent + 1, 0
            if sent or not failed or failed >= AWAY or len(rows) < batch:
                break
            await session.flush()
        await session.commit()
        return sent


async def send_withdrawals(grant_id: str | None = None) -> int:
    """Deliver private revocations after the local opt-out commits. Retry outages from the jobs worker."""
    async with session_scope() as session:
        query = select(OutboxEvent).where(
            OutboxEvent.topic == WITHDRAW,
            OutboxEvent.published_at.is_(None),
            OutboxEvent.set_aside_at.is_(None),
        )
        if grant_id is not None:
            query = query.where(OutboxEvent.key == grant_id)
        # New requests first, then the oldest failed attempt. A set of uninstalled
        # organisations must not block delivery to other organisations.
        rows = await session.scalars(
            query.order_by(OutboxEvent.last_error.asc().nulls_first(), OutboxEvent.created_at, OutboxEvent.id)
            .limit(50)
            .with_for_update(skip_locked=True)
        )
        sent = 0
        for row in rows.all():
            try:
                await get_core().withdraw_share(org_id=row.event["org_id"], grant_id=row.key)
            except CoreError as exc:
                row.last_error = f"{datetime.now(UTC).isoformat()} Core withdrawal HTTP {exc.status}"
                if exc.status == 422:
                    row.set_aside_at = datetime.now(UTC)
                elif exc.status >= 500:
                    break
                continue
            row.published_at, row.last_error = datetime.now(UTC), None
            sent += 1
        await session.commit()
        return sent


async def send_audits(batch: int = 200) -> int:
    """Entries for Core's audit trail, oldest first. Core away: all of them wait. Refused for good: that one is set
    aside, but the entry of an erasure stays open and raises an alarm in every round."""
    async with session_scope() as session:
        rows = await session.scalars(
            select(OutboxEvent)
            .where(OutboxEvent.topic == AUDIT, OutboxEvent.published_at.is_(None), OutboxEvent.set_aside_at.is_(None))
            .order_by(OutboxEvent.created_at, OutboxEvent.id)
            .limit(batch)
            .with_for_update(skip_locked=True)
        )
        sent = 0
        for row in rows.all():
            try:
                await get_core().audit(row.event)
            except CoreError as exc:
                row.last_error = f"{exc.status} {exc.code}".strip()
                if not lasting(exc):
                    logger.warning("audit entries wait for Core: %s", row.last_error)
                    break
                row.last_error = REFUSED + row.last_error
                if row.event["action"] == ERASED_DATA:
                    logger.error("ALARM audit entry %s of an erasure is refused by Core: %s", row.id, row.last_error)
                    continue
                row.set_aside_at = datetime.now(UTC)
                logger.error("audit entry %s set aside, Core refuses it: %s", row.id, row.last_error)
                continue
            await session.delete(row)  # it names people and now lives in Core
            sent += 1
        await session.commit()
        return sent


async def main() -> None:
    bootstrap = kafka_bootstrap("relay")
    if bootstrap is None:
        return
    from aiokafka import AIOKafkaProducer

    producer = AIOKafkaProducer(bootstrap_servers=bootstrap, enable_idempotence=True, acks="all")
    await producer.start()
    stop = stopping()
    try:
        while not stop.is_set():
            if not await relay_once(producer):
                try:
                    await asyncio.wait_for(stop.wait(), 1)
                except TimeoutError:
                    continue
    finally:
        await producer.stop()
        await close_db()


if __name__ == "__main__":
    run(main)
