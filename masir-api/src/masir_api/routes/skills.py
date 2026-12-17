"""The skill taxonomy (public) and the person's own ratings."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from masir_api.routes.deps import GoalsReader, GoalsReaderHuman, GoalsWriterHuman, Session
from masir_api.schemas.skill import (
    ProfileImportResponse,
    SkillAssessmentInfo,
    SkillAutocompleteResponse,
    UserSkillAssessmentRequest,
    UserSkillResponse,
    UserSkillsListResponse,
)
from masir_api.services.skill_service import (
    SkillTaxonomyService,
    assess_skills,
    my_skills,
    profile_suggestions,
    remove_skill,
)

router = APIRouter(prefix="/api/v1", tags=["skills"])


@router.get("/skills")
async def autocomplete_skills(
    session: Session,
    q: Annotated[str, Query(min_length=1, max_length=200)],
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> SkillAutocompleteResponse:
    return await SkillTaxonomyService(session).autocomplete(query_text=q, limit=limit)


@router.get("/skills/{skill_id}/assessment")
async def get_skill_assessment(skill_id: UUID, session: Session) -> SkillAssessmentInfo:
    return await SkillTaxonomyService(session).get_assessment_info(skill_id)


@router.get("/me/skills")
async def list_my_skills(who: GoalsReader, session: Session) -> UserSkillsListResponse:
    skills = await my_skills(session, who.sub)
    return UserSkillsListResponse(user_skills=skills, total_skills=len(skills))


@router.post("/me/skills")
async def submit_my_skills(
    request: UserSkillAssessmentRequest, who: GoalsWriterHuman, session: Session
) -> list[UserSkillResponse]:
    """Rate skills from 0 to 4. A skill rated before is updated. Returns the skills in this request."""
    await assess_skills(session, who.sub, request.skills)
    await session.commit()
    wanted = {item.skill_id for item in request.skills}
    return [skill for skill in await my_skills(session, who.sub) if skill.skill_id in wanted]


@router.delete("/me/skills/{skill_id}", status_code=204)
async def delete_my_skill(skill_id: UUID, who: GoalsWriterHuman, session: Session) -> Response:
    await remove_skill(session, who.sub, skill_id)
    await session.commit()
    return Response(status_code=204)


@router.post("/me/skills/import-profile")
async def import_from_profile(who: GoalsReaderHuman, session: Session) -> ProfileImportResponse:
    """Skills named on the person's Resana profile, for them to rate. Nothing is saved."""
    return await profile_suggestions(session, who)
