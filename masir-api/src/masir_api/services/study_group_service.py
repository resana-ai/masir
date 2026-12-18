"""Study groups: joined by a code, with a plan every member may change. Progress is never shared here."""

import hashlib
import secrets
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.errors import Problem, not_found
from masir_api.models import StudyGroup, StudyGroupMember, StudyGroupTopic
from masir_api.schemas.study_group import StudyGroupResponse, TopicCreate, TopicResponse
from masir_api.services.quota_service import lock_person

CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CAPACITY, MAX_GROUPS, MAX_TOPICS = 20, 5, 100


def _hash(code: str) -> str:
    return hashlib.sha256(code.strip().upper().replace("-", "").encode()).hexdigest()


def _new_code() -> tuple[str, str]:
    raw = "".join(secrets.choice(CODE_ALPHABET) for _ in range(12))
    return f"{raw[:4]}-{raw[4:8]}-{raw[8:]}", _hash(raw)


async def _members(session: AsyncSession, group_id: UUID) -> list[str]:
    rows = await session.scalars(
        select(StudyGroupMember.user_id)
        .where(StudyGroupMember.group_id == group_id)
        .order_by(StudyGroupMember.joined_at, StudyGroupMember.user_id)
    )
    return list(rows.all())


async def _room(session: AsyncSession, user_id: str) -> None:
    mine = await session.scalar(
        select(func.count()).select_from(StudyGroupMember).where(StudyGroupMember.user_id == user_id)
    )
    if (mine or 0) >= MAX_GROUPS:
        raise Problem(409, "too-many-groups", f"A person is in at most {MAX_GROUPS} study groups", limit=MAX_GROUPS)


async def create(session: AsyncSession, user_id: str, name: str) -> tuple[StudyGroup, str]:
    await lock_person(session, user_id)
    await _room(session, user_id)
    code, hashed = _new_code()
    group = StudyGroup(name=name, join_code_hash=hashed)
    session.add(group)
    await session.flush()
    session.add(StudyGroupMember(group_id=group.id, user_id=user_id))
    await session.flush()
    return group, code


async def join(session: AsyncSession, user_id: str, code: str) -> StudyGroup:
    await lock_person(session, user_id)
    group = await session.scalar(select(StudyGroup).where(StudyGroup.join_code_hash == _hash(code)).with_for_update())
    members = await _members(session, group.id) if group else []
    if group is None or (len(members) >= CAPACITY and user_id not in members):
        raise Problem(410, "group-code-invalid", "This code is not valid or the group is full")
    if user_id not in members:
        await _room(session, user_id)
        session.add(StudyGroupMember(group_id=group.id, user_id=user_id))
        await session.flush()
    return group


async def mine(session: AsyncSession, user_id: str, group_id: UUID) -> StudyGroup:
    group = await session.scalar(
        select(StudyGroup)
        .join(StudyGroupMember, StudyGroupMember.group_id == StudyGroup.id)
        .where(StudyGroup.id == group_id, StudyGroupMember.user_id == user_id)
        .with_for_update(of=StudyGroup)
    )
    if group is None:
        raise not_found("study-group")
    return group


async def view(session: AsyncSession, user_id: str, group: StudyGroup) -> StudyGroupResponse:
    members = await _members(session, group.id)
    topics = await session.scalars(
        select(StudyGroupTopic)
        .where(StudyGroupTopic.group_id == group.id)
        .order_by(StudyGroupTopic.due_on, StudyGroupTopic.created_at)
    )
    return StudyGroupResponse(
        id=group.id,
        name=group.name,
        members=len(members),
        capacity=CAPACITY,
        organiser=members[:1] == [user_id],
        topics=[TopicResponse.model_validate(topic) for topic in topics.all()],
    )


async def list_mine(session: AsyncSession, user_id: str) -> list[StudyGroupResponse]:
    groups = await session.scalars(
        select(StudyGroup)
        .join(StudyGroupMember, StudyGroupMember.group_id == StudyGroup.id)
        .where(StudyGroupMember.user_id == user_id)
        .order_by(StudyGroupMember.joined_at)
    )
    return [await view(session, user_id, group) for group in groups.all()]


async def renew_code(session: AsyncSession, user_id: str, group: StudyGroup) -> str:
    if (await _members(session, group.id))[:1] != [user_id]:
        raise Problem(403, "not-organiser", "Only the organiser of the group makes a new code")
    code, group.join_code_hash = _new_code()
    await session.flush()
    return code


async def add_topic(session: AsyncSession, group: StudyGroup, request: TopicCreate) -> None:
    count = await session.scalar(
        select(func.count()).select_from(StudyGroupTopic).where(StudyGroupTopic.group_id == group.id)
    )
    if (count or 0) >= MAX_TOPICS:
        raise Problem(409, "too-many-topics", f"A plan holds at most {MAX_TOPICS} topics", limit=MAX_TOPICS)
    session.add(StudyGroupTopic(group_id=group.id, **request.model_dump()))
    await session.flush()


async def remove_topic(session: AsyncSession, group: StudyGroup, topic_id: UUID) -> None:
    topic = await session.scalar(
        select(StudyGroupTopic).where(StudyGroupTopic.id == topic_id, StudyGroupTopic.group_id == group.id)
    )
    if topic is None:
        raise not_found("topic")
    await session.delete(topic)
    await session.flush()


async def leave(session: AsyncSession, user_id: str, group: StudyGroup) -> None:
    await session.execute(
        delete(StudyGroupMember).where(StudyGroupMember.group_id == group.id, StudyGroupMember.user_id == user_id)
    )
    await remove_empty(session)


async def remove_empty(session: AsyncSession) -> None:
    """A group without members can be opened by nobody."""
    anybody = select(StudyGroupMember.user_id).where(StudyGroupMember.group_id == StudyGroup.id).exists()
    await session.execute(delete(StudyGroup).where(~anybody).execution_options(synchronize_session=False))
