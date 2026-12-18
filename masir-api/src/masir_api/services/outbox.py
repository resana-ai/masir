"""Announce a change in the same transaction that makes it. ``workers.relay`` sends it on."""

import os
from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.events import make_event, topic_of
from masir_api.models import OutboxEvent

AUDIT = "core.audit"  # not a Kafka topic: these rows go to Core's audit trail
WITHDRAW = "core.withdraw_share"  # private delivery to Core's grants API
ERASED_DATA = "masir.data.erased"
REFUSED = "refused: "  # how ``last_error`` of an audit entry begins when Core will not take it


def withdraw_share(session: AsyncSession, org_id: str, grant_id: str) -> None:
    """Keep the withdrawal even when the person deletes their membership or account."""
    session.add(OutboxEvent(id=f"wdr_{uuid4().hex}", topic=WITHDRAW, key=grant_id, event={"org_id": org_id}))


def announce(session: AsyncSession, type_: str, *, key: str, user_id: str, data: dict[str, Any]) -> None:
    source = os.environ.get("MASIR_API_URL", "http://localhost:9350").rstrip("/")
    event = make_event(type_, subject=key, data={**data, "user_id": user_id}, source=source)
    session.add(OutboxEvent(id=event["id"], topic=topic_of(type_), key=key, user_id=user_id, event=event))


def record(session: AsyncSession, actor: str, action: str, target: str, *, org_id: str | None = None) -> None:
    """An entry for Core's audit trail. The row has no ``user_id``, so that erasing the person leaves it to be sent."""
    id_ = f"aud_{uuid4().hex}"  # Core may get an entry twice when its answer is lost; the id shows that
    entry = {"actor_id": actor, "action": f"masir.{action}", "target": target, "meta": {"entry_id": id_}}
    session.add(OutboxEvent(id=id_, topic=AUDIT, key=target, event={**entry, **({"org_id": org_id} if org_id else {})}))
