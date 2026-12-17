"""Three numbers for Prometheus, read from the database by whoever answers ``/metrics``.

The relay and the consumer have no address of their own.
Alerts: deploy/helm/masir/templates/prometheusrule.yaml.
"""

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.models import OutboxEvent, ProcessedEvent
from masir_api.services.outbox import AUDIT, REFUSED


def text(data_requests: int, entries: int, oldest: float) -> str:
    return (
        "# HELP masir_refused Refused, so set aside or still open; see docs/runbooks/event-relay.md\n"
        "# TYPE masir_refused gauge\n"
        f'masir_refused{{kind="data_request"}} {data_requests}\n'
        f'masir_refused{{kind="entry"}} {entries}\n'
        "# HELP masir_outbox_oldest_waiting_seconds Age of the oldest row that still waits\n"
        "# TYPE masir_outbox_oldest_waiting_seconds gauge\n"
        f"masir_outbox_oldest_waiting_seconds {oldest:.0f}\n"
    )


async def numbers(session: AsyncSession) -> str:
    unsent = OutboxEvent.published_at.is_(None), OutboxEvent.set_aside_at.is_(None)
    count = select(func.count())
    open_requests = await session.scalar(count.where(ProcessedEvent.open_event.is_not(None)))
    erasures = await session.scalar(
        count.where(*unsent, OutboxEvent.topic == AUDIT, OutboxEvent.last_error.startswith(REFUSED))
    )
    aside = await session.scalar(count.where(OutboxEvent.set_aside_at.is_not(None)))
    passed_over = await session.scalar(
        count.where(ProcessedEvent.last_error.is_not(None), ProcessedEvent.open_event.is_(None))
    )
    first = await session.scalar(select(func.min(OutboxEvent.created_at)).where(*unsent))
    age = (datetime.now(UTC) - first).total_seconds() if first else 0
    return text((open_requests or 0) + (erasures or 0), (aside or 0) + (passed_over or 0), age)
