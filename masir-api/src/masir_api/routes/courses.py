"""Practice exercises, the courses inside a step of a roadmap, and where the catalogue comes from."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Response

from masir_api.routes.deps import GoalsReader, GoalsWriterHuman, Session
from masir_api.schemas.course import (
    CourseChoice,
    CourseOption,
    ExerciseLevel,
    ExerciseList,
    PracticeAdd,
    PracticeChange,
    PracticeResponse,
    PublicSource,
)
from masir_api.schemas.roadmap import MilestoneResponse
from masir_api.schemas.role import LabourMarket
from masir_api.services import course_plan, course_sync, exercise_service, labour_service

router = APIRouter(prefix="/api/v1", tags=["courses"])


@router.get("/labour-market")
async def labour_market(session: Session) -> LabourMarket:
    """Iran's official unemployment and participation rates by quarter."""
    return await labour_service.latest(session)


@router.get("/course-sources")
async def course_sources(session: Session) -> list[PublicSource]:
    """The sites that are read, and when. A site that is switched off and has no rows is left out."""
    return [
        # The stored result describes a past read. Public consumers only see
        # status, so old courses on a disabled site must not look current.
        PublicSource.model_validate(state.model_dump() | {"status": state.status if state.enabled else "stopped"})
        for state in await course_sync.states(session)
        if state.allowed and (state.enabled or state.courses or state.exercises)
    ]


@router.get("/exercises")
async def list_exercises(
    session: Session,
    q: Annotated[str | None, Query(max_length=120)] = None,
    skill_id: Annotated[list[UUID] | None, Query(max_length=20, description="Any of these skills")] = None,
    topic: Annotated[str | None, Query(max_length=60)] = None,
    level: ExerciseLevel | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ExerciseList:
    return await exercise_service.find(
        session, q=q, skill_ids=skill_id, topic=topic, level=level, page=page, page_size=page_size
    )


@router.get("/milestones/{milestone_id}/exercises")
async def list_practice(milestone_id: UUID, who: GoalsReader, session: Session) -> list[PracticeResponse]:
    return await exercise_service.practice(session, milestone_id, who.sub)


@router.post("/milestones/{milestone_id}/exercises", status_code=201)
async def add_practice(
    milestone_id: UUID, request: PracticeAdd, who: GoalsWriterHuman, session: Session
) -> list[PracticeResponse]:
    await exercise_service.add(session, milestone_id, request.exercise_id, who.sub)
    await session.commit()
    return await exercise_service.practice(session, milestone_id, who.sub)


@router.patch("/milestones/{milestone_id}/exercises/{exercise_id}")
async def mark_practice(
    milestone_id: UUID, exercise_id: UUID, request: PracticeChange, who: GoalsWriterHuman, session: Session
) -> list[PracticeResponse]:
    """The person's own word; Masir cannot see an account on another site."""
    await exercise_service.mark(session, milestone_id, exercise_id, who.sub, request.done)
    await session.commit()
    return await exercise_service.practice(session, milestone_id, who.sub)


@router.delete("/milestones/{milestone_id}/exercises/{exercise_id}", status_code=204)
async def remove_practice(milestone_id: UUID, exercise_id: UUID, who: GoalsWriterHuman, session: Session) -> Response:
    await exercise_service.remove(session, milestone_id, exercise_id, who.sub)
    await session.commit()
    return Response(status_code=204)


@router.get("/milestones/{milestone_id}/courses")
async def course_options(
    milestone_id: UUID,
    who: GoalsReader,
    session: Session,
    instead_of: Annotated[UUID | None, Query(description="Compare each course with this one of the step")] = None,
    first_language: Literal["fa", "en"] = "fa",
    every: Annotated[bool, Query(description="Also those that do not fit the goal's learning choices")] = False,
) -> list[CourseOption]:
    """Courses of the catalogue for the skills of this step that are not in it yet, as the goal says one learns."""
    return await course_plan.options(
        session, milestone_id, who.sub, instead_of=instead_of, first_language=first_language, every=every
    )


@router.post("/milestones/{milestone_id}/courses")
async def choose_course(
    milestone_id: UUID, request: CourseChoice, who: GoalsWriterHuman, session: Session
) -> MilestoneResponse:
    """Adds a course to the step, or puts it in the place of ``instead_of``; open tasks of the week follow."""
    milestone = await course_plan.choose(session, milestone_id, who.sub, request.resource_id, request.instead_of)
    await session.commit()
    return MilestoneResponse.model_validate(milestone)


@router.delete("/milestones/{milestone_id}/courses/{resource_id}")
async def take_course_out(
    milestone_id: UUID, resource_id: UUID, who: GoalsWriterHuman, session: Session
) -> MilestoneResponse:
    milestone = await course_plan.take_out(session, milestone_id, who.sub, resource_id)
    await session.commit()
    return MilestoneResponse.model_validate(milestone)
