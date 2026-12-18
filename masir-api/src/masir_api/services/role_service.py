"""
Role service providing search, filtering, and ESCO/ISCO mapping functionality.

Features:
- Full-text search with Persian, English, and Finglish normalization
- Level filtering (intern, junior, mid, senior)
- Category filtering
- Pagination support
- ESCO/ISCO classification mapping
"""

from uuid import UUID

from sqlalchemy import ColumnElement, and_, false, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.errors import Problem, not_found
from masir_api.models.role import Role
from masir_api.schemas.role import (
    MarketSummary,
    Pagination,
    RoleDetailResponse,
    RoleListResponse,
    RoleResponse,
    RoleSkillRequirementSchema,
)
from masir_api.services.market_service import market_demand
from masir_api.services.normalizer import TextNormalizer, has_words, search_words


class RoleService:
    """Service for managing and querying career roles."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def role(self, reference: str) -> Role:
        """A role by id or slug."""
        try:
            wanted = Role.id == UUID(reference)
        except ValueError:
            wanted = Role.slug == reference
        found = await self.session.scalar(
            select(Role).where(wanted).options(selectinload(Role.skill_requirements))
        )
        if found is None:
            raise not_found("role")
        return found

    async def role_by_title(self, reference: str, level: str | None = None) -> Role:
        """What an agent says: an id, a slug, or a title in Persian or English at a level."""
        try:
            return await self.role(reference)
        except Problem:
            wanted = TextNormalizer.normalize(reference)
        query = select(Role).options(selectinload(Role.skill_requirements)).order_by(Role.title_en, Role.slug)
        if level:
            query = query.where(Role.level == level)
        for candidate in (await self.session.scalars(query)).all():
            if wanted in {TextNormalizer.normalize(candidate.title_fa), TextNormalizer.normalize(candidate.title_en)}:
                return candidate
        raise not_found("role")

    async def detail(self, reference: str) -> RoleDetailResponse:
        role = await self.role(reference)
        summary = (await market_demand(self.session, role)).market_summary
        return self._build_role_detail_response(role, summary if summary.total_postings else None)

    async def search_roles(
        self,
        query_text: str | None = None,
        level: str | None = None,
        category: str | None = None,
        esco_id: str | None = None,
        isco_code: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> RoleListResponse:
        """
        Search and filter roles with full-text search and normalization.

        Args:
            query_text: Search term (supports Persian, English, Finglish)
            level: Experience level filter (intern, junior, mid, senior)
            category: Career category filter
            esco_id: ESCO classification filter
            isco_code: ISCO-08 classification filter
            limit: Results per page (capped at 100)
            offset: Pagination offset

        Returns:
            RoleListResponse with matched roles and pagination metadata
        """
        # Cap limit at 100 per API design
        limit = min(max(1, limit), 100)
        offset = max(0, offset)

        # Build base query
        query = select(Role)
        count_query = select(func.count(Role.id))

        filters = []

        # Apply text search filter with normalization
        if query_text:
            text_filter = self._build_text_search_filter(query_text)
            if text_filter is not None:
                filters.append(text_filter)

        # Apply categorical filters
        if level:
            filters.append(Role.level == level)

        if category:
            filters.append(Role.category == category)

        if esco_id:
            filters.append(Role.esco_id == esco_id)

        if isco_code:
            filters.append(Role.isco_code == isco_code)

        # Apply filters to both queries
        if filters:
            query = query.where(and_(*filters))
            count_query = count_query.where(and_(*filters))

        # Get total count
        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        # Apply ordering and pagination
        query = (
            query.order_by(Role.created_at.desc())
            .offset(offset)
            .limit(limit)
        )

        # Execute search query
        result = await self.session.execute(query)
        roles = result.scalars().all()

        # Convert to response schemas
        role_responses = [RoleResponse.model_validate(role) for role in roles]

        # Calculate pagination metadata
        has_next = (offset + limit) < total
        pagination = Pagination(
            total=total,
            limit=limit,
            offset=offset,
            has_next=has_next,
        )

        return RoleListResponse(roles=role_responses, pagination=pagination)

    def _build_text_search_filter(self, query_text: str) -> ColumnElement[bool] | None:
        """Every word, in Persian, English or Finglish, somewhere in the titles or the descriptions."""
        if not search_words(query_text):  # signs only
            return false() if query_text.strip() else None
        columns = (Role.title_fa, Role.title_en, Role.description_fa, Role.description_en)
        return or_(
            has_words(query_text, *columns), has_words(TextNormalizer.transliterate_finglish(query_text), *columns)
        )

    def _build_role_detail_response(
        self, role: Role, market_summary: MarketSummary | None
    ) -> RoleDetailResponse:
        """Construct RoleDetailResponse with skill requirements."""
        # Convert skill requirements to schemas
        skill_reqs = [
            RoleSkillRequirementSchema(
                skill_id=req.skill_id,
                skill_name_fa=req.skill_name_fa,
                skill_name_en=req.skill_name_en,
                importance=req.importance,
                min_level=req.min_level,
                market_demand=req.market_demand,
            )
            for req in role.skill_requirements
        ]

        # Convert to dictionary and create response
        role_data = {
            "id": role.id,
            "slug": role.slug,
            "title_fa": role.title_fa,
            "title_en": role.title_en,
            "description_fa": role.description_fa,
            "description_en": role.description_en,
            "level": role.level,
            "category": role.category,
            "esco_id": role.esco_id,
            "isco_code": role.isco_code,
            "created_at": role.created_at,
            "skill_requirements": skill_reqs,
            "market_summary": market_summary,
        }

        return RoleDetailResponse(**role_data)
