"""Everything Masir holds about one person: export it, or erase it.

Both walk every table that has a ``user_id`` column, so a table added later is covered without a change here.
"""

from datetime import UTC, date, datetime, time
from hashlib import sha256
from typing import Any
from uuid import UUID

from sqlalchemy import Table, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.database import ApiBase
from masir_api.models import (
    Cohort,
    CohortMember,
    Milestone,
    OpsLog,
    PracticeProject,
    ProcessedEvent,
    Roadmap,
    WeeklyPlan,
    WeeklyTask,
)
from masir_api.services.outbox import withdraw_share
from masir_api.services.quota_service import lock_person
from masir_api.services.study_group_service import remove_empty

INTERNAL = {"outbox"}  # delivery copies of the rows below
SECRET = {"token_hash", "join_code_hash"}
ERASED = "erased"


def revocation_prefix(user_id: str) -> str:
    """Only this person's badge replay markers, separate from broker event IDs."""
    return "badge-revoked:" + sha256(user_id.encode()).hexdigest()[:32] + ":"


def personal_tables() -> list[Table]:
    return [table for table in ApiBase.metadata.sorted_tables if "user_id" in table.c]


def _plain(value: Any) -> Any:
    if isinstance(value, datetime | date | time):
        return value.isoformat()
    return str(value) if isinstance(value, UUID) else value


async def export_person(session: AsyncSession, user_id: str) -> dict[str, Any]:
    queries = {
        table.name: select(table).where(table.c.user_id == user_id)
        for table in personal_tables()
        if table.name not in INTERNAL
    }
    milestones = select(Milestone.id).join(Roadmap).where(Roadmap.user_id == user_id)
    children = {
        Milestone: Milestone.id.in_(milestones),
        PracticeProject: PracticeProject.milestone_id.in_(milestones),
        WeeklyTask: WeeklyTask.weekly_plan_id.in_(select(WeeklyPlan.id).where(WeeklyPlan.user_id == user_id)),
    }
    for model, mine in children.items():
        table = ApiBase.metadata.tables[f"api.{model.__tablename__}"]
        queries[table.name] = select(table).where(mine)
    data = {}
    for name, query in queries.items():
        rows = await session.execute(query)
        data[name] = [{k: _plain(v) for k, v in row.items() if k not in SECRET} for row in rows.mappings().all()]
    return {"format": "masir-export/1", "exported_at": datetime.now(UTC).isoformat(), "user_id": user_id, "data": data}


async def erase_person(session: AsyncSession, user_id: str) -> dict[str, int]:
    """Delete it all in one transaction; the caller commits. Returns rows removed per table.

    Milestones, projects and weekly tasks go with their parent row. Records that belong to an organisation or
    to Resana's staff log stay, without the person's id.
    """
    await lock_person(session, user_id)
    await session.execute(
        delete(ProcessedEvent).where(
            ProcessedEvent.type == "tavan.badge.revoked",
            ProcessedEvent.event_id.startswith(revocation_prefix(user_id)),
        )
    )
    grants = await session.execute(
        select(Cohort.org_id, CohortMember.grant_id)
        .join(CohortMember, CohortMember.cohort_id == Cohort.id)
        .where(CohortMember.user_id == user_id, CohortMember.grant_id.is_not(None))
    )
    for org_id, grant_id in grants:
        if grant_id:
            withdraw_share(session, org_id, grant_id)
    removed = {}
    for table in reversed(personal_tables()):
        count = await session.scalar(select(func.count()).select_from(table).where(table.c.user_id == user_id))
        if count:
            await session.execute(delete(table).where(table.c.user_id == user_id))
            removed[table.name] = int(count)
    await session.execute(update(Cohort).where(Cohort.created_by == user_id).values(created_by=ERASED))
    await session.execute(update(OpsLog).where(OpsLog.actor == user_id).values(actor=ERASED))
    await remove_empty(session)
    session.expire_all()
    return removed
