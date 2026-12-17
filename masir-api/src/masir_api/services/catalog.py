"""The planner's view of the resource catalogue. A roadmap can only point to rows of this table."""

from uuid import UUID

from planner.catalog.ranking import NeutralResourceRanker, RankingCandidate, UserRankingPreferences
from planner.engine.catalog_validator import CatalogResource
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.models import LearningResource, ResourceSkillTag

LEVELS = {"beginner": 1, "intermediate": 2, "advanced": 3}
MOST = 12  # of the best for one skill; a planner needs no longer list
NEUTRAL_QUALITY = 3.0  # the middle of the scale, for ranking a resource no editor has scored


def is_free(resource: LearningResource) -> bool:
    """Its page says it costs nothing. A price nobody could read is unknown, not free."""
    prices = [p for p in (resource.price_toman, resource.price_usd) if p is not None]
    return bool(prices) and not any(prices)


def quality(resource: LearningResource) -> float:
    """The editor's score; without one, what the site's own learners say, held near the middle while few have spoken."""
    if resource.quality_score is not None:
        return resource.quality_score
    count = resource.source_ratings_count or 0
    return ((resource.source_rating or 0) * count + NEUTRAL_QUALITY * 20) / (count + 20)


def candidate(resource: LearningResource, relevance: float, *, flip_affiliate: bool = False) -> RankingCandidate:
    return RankingCandidate(
        id=resource.id,
        title=resource.title,
        relevance_score=relevance,
        quality_score=quality(resource),
        language=resource.language,
        format=resource.format,
        access_label=resource.access_label,
        is_free=is_free(resource),
        is_affiliate=resource.is_affiliate != flip_affiliate,
        status=resource.status,
    )


class Catalog:
    """``planner.engine.catalog_validator.CatalogValidator``'s ``catalog_service``."""

    def __init__(self, session: AsyncSession, language: str) -> None:
        self.session = session
        self.language = language

    async def get_resources_for_skill(self, skill_id: UUID) -> list[CatalogResource]:
        rows = await self.session.execute(
            select(LearningResource, ResourceSkillTag.relevance_score)
            .join(ResourceSkillTag, ResourceSkillTag.resource_id == LearningResource.id)
            .where(ResourceSkillTag.skill_id == skill_id, LearningResource.status == "active")
            .options(selectinload(LearningResource.provider))
        )
        found = {row.id: (row, relevance) for row, relevance in rows.all()}
        ranked = NeutralResourceRanker().rank_resources(
            [candidate(row, relevance) for row, relevance in found.values()],
            UserRankingPreferences(preferred_language=self.language),
        )
        return [self._convert(found[c.id][0], skill_id) for c, _ in ranked[:MOST]]

    @staticmethod
    def _convert(row: LearningResource, skill_id: UUID) -> CatalogResource:
        return CatalogResource(
            id=row.id,
            title=row.title,
            resource_type=row.format,
            url=row.url,
            status=row.status,
            skill_ids=[skill_id],
            difficulty_level=LEVELS.get(row.level or "", 2),
            estimated_hours=row.duration_hours,
            language=row.language,
            provider=row.provider.name,
            is_free=is_free(row),
            iran_accessible=row.access_label == "direct",
        )
