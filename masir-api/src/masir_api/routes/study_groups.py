"""Study groups of the signed-in person. Not for agents: joining and leaving are the person's own decisions."""

from uuid import UUID

from fastapi import APIRouter, Response

from masir_api.routes.deps import GoalsReaderHuman, GoalsWriterHuman, Session
from masir_api.schemas.study_group import (
    StudyGroupCode,
    StudyGroupCreate,
    StudyGroupJoin,
    StudyGroupResponse,
    TopicCreate,
)
from masir_api.services import study_group_service as service
from masir_api.services.rate_limit import SLOW, allow

router = APIRouter(prefix="/api/v1/me/study-groups", tags=["study groups"])


@router.get("")
async def list_study_groups(who: GoalsReaderHuman, session: Session) -> list[StudyGroupResponse]:
    return await service.list_mine(session, who.sub)


@router.post("", status_code=201)
async def create_study_group(request: StudyGroupCreate, who: GoalsWriterHuman, session: Session) -> StudyGroupCode:
    group, code = await service.create(session, who.sub, request.name)
    await session.commit()
    return StudyGroupCode(id=group.id, code=code)


@router.post("/join")
async def join_study_group(request: StudyGroupJoin, who: GoalsWriterHuman, session: Session) -> StudyGroupResponse:
    await allow("codes", who.sub, SLOW)
    group = await service.join(session, who.sub, request.code)
    await session.commit()
    return await service.view(session, who.sub, group)


@router.post("/{group_id}/code")
async def renew_study_group_code(group_id: UUID, who: GoalsWriterHuman, session: Session) -> StudyGroupCode:
    group = await service.mine(session, who.sub, group_id)
    code = await service.renew_code(session, who.sub, group)
    await session.commit()
    return StudyGroupCode(id=group.id, code=code)


@router.post("/{group_id}/topics", status_code=201)
async def add_topic(
    group_id: UUID, request: TopicCreate, who: GoalsWriterHuman, session: Session
) -> StudyGroupResponse:
    group = await service.mine(session, who.sub, group_id)
    await service.add_topic(session, group, request)
    await session.commit()
    return await service.view(session, who.sub, group)


@router.delete("/{group_id}/topics/{topic_id}")
async def remove_topic(group_id: UUID, topic_id: UUID, who: GoalsWriterHuman, session: Session) -> StudyGroupResponse:
    group = await service.mine(session, who.sub, group_id)
    await service.remove_topic(session, group, topic_id)
    await session.commit()
    return await service.view(session, who.sub, group)


@router.delete("/{group_id}/membership", status_code=204)
async def leave_study_group(group_id: UUID, who: GoalsWriterHuman, session: Session) -> Response:
    """The group ends when its last member leaves."""
    await service.leave(session, who.sub, await service.mine(session, who.sub, group_id))
    await session.commit()
    return Response(status_code=204)
