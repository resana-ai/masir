"""The weekly plan as a calendar feed. The link is a random secret of which only the hash is stored."""

import hashlib
import secrets
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.models import CalendarFeed, WeeklyPlan
from masir_api.services.quota_service import lock_person
from masir_api.workers.nudge_worker import DEFAULT_TIMEZONE, resolve_timezone


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def rotate_feed(session: AsyncSession, user_id: str) -> str:
    """A new link. The previous one stops working."""
    # Revocation must wait even if this is the first link and no feed row exists to lock yet.
    await lock_person(session, user_id)
    token = secrets.token_urlsafe(32)
    row = {"token_hash": _hash(token), "created_at": datetime.now(UTC)}
    await session.execute(
        insert(CalendarFeed).values(user_id=user_id, **row).on_conflict_do_update(index_elements=["user_id"], set_=row)
    )
    return token


async def revoke_feed(session: AsyncSession, user_id: str) -> None:
    await lock_person(session, user_id)
    await session.execute(delete(CalendarFeed).where(CalendarFeed.user_id == user_id))


async def feed_owner(session: AsyncSession, token: str) -> str | None:
    return await session.scalar(select(CalendarFeed.user_id).where(CalendarFeed.token_hash == _hash(token)))


def _text(value: str) -> str:
    """RFC 5545 text: no user or catalogue text can add a line of its own."""
    value = value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return value.replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n")


def _fold(line: str) -> str:
    """Lines of at most 75 octets, split between characters."""
    parts: list[str] = []
    current = b""
    for char in line:
        encoded = char.encode()
        if len(current) + len(encoded) > (74 if parts else 75):
            parts.append(current.decode())
            current = b""
        current += encoded
    return "\r\n ".join([*parts, current.decode()])


async def calendar_feed(session: AsyncSession, user_id: str) -> str:
    rows = await session.scalars(
        select(WeeklyPlan)
        .where(WeeklyPlan.user_id == user_id, WeeklyPlan.end_date >= date.today() - timedelta(days=14))
        .options(selectinload(WeeklyPlan.tasks))
        .order_by(WeeklyPlan.start_date)
    )
    zone = resolve_timezone(DEFAULT_TIMEZONE)
    stamp = "%Y%m%dT%H%M%SZ"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Resana//Masir//FA",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:برنامهٔ مسیر",
        f"X-WR-TIMEZONE:{DEFAULT_TIMEZONE}",
    ]
    for plan in rows.all():
        for index, task in enumerate(t for t in plan.tasks if t.status != "skipped"):
            start = datetime.combine(plan.start_date + timedelta(days=index % 5 if task.day is None else task.day), time(18, 0), tzinfo=zone)
            end = start + timedelta(hours=task.estimated_hours)
            lines += [
                "BEGIN:VEVENT",
                f"UID:task-{task.id}@masir.resana.ai",
                f"DTSTAMP:{datetime.now(UTC).strftime(stamp)}",
                f"DTSTART:{start.astimezone(UTC).strftime(stamp)}",
                f"DTEND:{end.astimezone(UTC).strftime(stamp)}",
                f"SUMMARY:{_text(task.title)}",
                *([f"URL:{task.url}"] if task.url else []),
                "STATUS:CONFIRMED",
                "CATEGORIES:Learning",
                "END:VEVENT",
            ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(line) for line in lines) + "\r\n"
