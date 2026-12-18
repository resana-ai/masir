"""
Resource Catalog Service for Masir API.

Handles:
- Catalog retrieval with neutral ranking and multi-attribute filtering
- Single resource detail with accessible alternative resolution
- User resource actions: bookmarking (save/unsave), 1-5 rating, and broken link reporting
- Automatic status update to 'broken' upon reaching 3 user reports (Constitution threshold)
"""

from typing import Literal
from uuid import UUID

from sqlalchemy import ColumnElement, and_, case, false, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.errors import Problem, not_found
from masir_api.models import Skill
from masir_api.models.resource import LearningResource, ResourceSkillTag, UserResourceAction
from masir_api.schemas.resource import (
    LearningResourceDetailResponse,
    LearningResourceResponse,
    ResourceActionResponse,
)
from masir_api.services.catalog import is_free
from masir_api.services.normalizer import search_words
from masir_api.services.quota_service import Plan, lock_person
from masir_api.sources.base import Matcher

Sort = Literal["best", "cheapest", "shortest", "rating", "newest"]


def _free() -> ColumnElement[bool]:
    """The same rule as ``is_free``: a price is known and none is above zero."""
    return and_(
        func.coalesce(LearningResource.price_toman, LearningResource.price_usd).is_not(None),
        func.coalesce(LearningResource.price_toman, 0) == 0,
        func.coalesce(LearningResource.price_usd, 0) == 0,
    )


class ResourceService:
    """Service for querying and interacting with learning resources."""

    BROKEN_THRESHOLD: int = 3  # 3 user reports triggers broken status

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_resources(
        self,
        skill_ids: list[UUID] | None = None,
        q: str | None = None,
        source: str | None = None,
        language: str | None = None,
        format_type: str | None = None,
        level: str | None = None,
        access_label: str | None = None,
        free_only: bool = False,
        max_price: int | None = None,
        max_hours: int | None = None,
        min_rating: float | None = None,
        non_affiliate_only: bool = False,
        first_language: str = "fa",
        languages: list[str] | None = None,
        formats: list[str] | None = None,
        sort: Sort = "best",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[LearningResourceResponse], int]:
        """The catalogue in a neutral order. No order looks at who pays a commission.

        A filter on price, length or rating leaves out the courses that do not state it: unknown is not cheap.
        """
        price = case((_free(), 0), else_=LearningResource.price_toman)
        minutes = func.coalesce(LearningResource.duration_minutes, LearningResource.duration_hours * 60)
        # a mean of three votes says little: every mean is drawn towards 4 as if 20 more people had said so
        rating = (LearningResource.source_rating * LearningResource.source_ratings_count + 4.0 * 20) / (
            LearningResource.source_ratings_count + 20
        )
        query = select(LearningResource).where(LearningResource.status == "active")
        if words := search_words(q or ""):
            about = Matcher((await self.session.scalars(select(Skill))).all()).find(q or "")
            found = and_(*(LearningResource.search_text.contains(word, autoescape=True) for word in words))
            if about:
                found = or_(found, LearningResource.skill_tags.any(ResourceSkillTag.skill_id.in_(about)))
            query = query.where(found)
        elif q and q.strip():  # signs only
            query = query.where(false())
        if skill_ids is not None:
            query = query.where(LearningResource.skill_tags.any(ResourceSkillTag.skill_id.in_(skill_ids)))
        for column, wanted in (
            (LearningResource.source, [source]),
            (LearningResource.language, [language]),
            (LearningResource.language, languages),
            (LearningResource.format, [format_type]),
            (LearningResource.format, formats),
            (LearningResource.level, [level]),
            (LearningResource.access_label, [access_label]),
        ):
            if chosen := [one for one in wanted or [] if one]:
                query = query.where(column.in_(chosen))
        if free_only:
            query = query.where(_free())
        if max_price is not None:
            query = query.where(price <= max_price)
        if max_hours is not None:
            query = query.where(minutes <= max_hours * 60)
        if min_rating is not None:
            query = query.where(LearningResource.source_rating >= min_rating)
        if non_affiliate_only:
            query = query.where(LearningResource.is_affiliate.is_(False))
        total = await self.session.scalar(select(func.count()).select_from(query.subquery())) or 0
        orders = {
            "best": (
                case((LearningResource.language == first_language, 0), else_=1),
                LearningResource.quality_score.desc().nulls_last(),
                rating.desc().nulls_last(),
            ),
            "cheapest": (price.asc().nulls_last(),),
            "shortest": (minutes.asc().nulls_last(),),
            "rating": (rating.desc().nulls_last(),),
            "newest": (LearningResource.created_at.desc(),),
        }
        rows = await self.session.scalars(
            query.options(selectinload(LearningResource.provider), selectinload(LearningResource.skill_tags))
            .order_by(*orders[sort], LearningResource.title, LearningResource.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        resources = list(rows.all())
        ratings = await self._ratings([r.id for r in resources])
        return [self._to_response_schema(res, ratings) for res in resources], total

    async def compare(self, ids: list[UUID]) -> list[LearningResourceResponse]:
        """Two or three courses in the order they were asked for."""
        wanted = list(dict.fromkeys(ids))
        if not 2 <= len(wanted) <= 3:
            raise Problem(422, "compare-two-or-three", "Name two or three different courses")
        rows = await self.session.scalars(
            select(LearningResource)
            .where(LearningResource.id.in_(wanted))
            .options(selectinload(LearningResource.provider), selectinload(LearningResource.skill_tags))
        )
        found = {row.id: row for row in rows.all()}
        if len(found) < len(wanted):
            raise not_found("resource")
        ratings = await self._ratings(wanted)
        return [self._to_response_schema(found[id_], ratings) for id_ in wanted]

    async def get_resource_by_id(
        self, resource_id: UUID
    ) -> LearningResourceDetailResponse:
        """
        Get resource by ID with provider, skill tags, and accessible alternatives.
        """
        query = (
            select(LearningResource)
            .options(
                selectinload(LearningResource.provider),
                selectinload(LearningResource.skill_tags),
            )
            .where(LearningResource.id == resource_id)
        )
        res = await self.session.execute(query)
        resource = res.scalar_one_or_none()
        if not resource:
            raise not_found("resource")

        base_response = self._to_response_schema(resource, await self._ratings([resource.id]))

        # If resource is restricted (limited, fx_payment) or broken, resolve alternatives
        alternatives = []
        if resource.access_label != "direct" or resource.status == "broken":
            alternatives = await self._find_accessible_alternatives(resource)

        return LearningResourceDetailResponse(
            **base_response.model_dump(),
            accessible_alternatives=alternatives,
        )

    async def _find_accessible_alternatives(
        self, resource: LearningResource
    ) -> list[LearningResourceResponse]:
        """Find accessible direct alternatives for the same skills."""
        skill_ids = [st.skill_id for st in resource.skill_tags]
        if not skill_ids:
            return []

        query = (
            select(LearningResource)
            .options(
                selectinload(LearningResource.provider),
                selectinload(LearningResource.skill_tags),
            )
            .where(
                and_(
                    LearningResource.id != resource.id,
                    LearningResource.status == "active",
                    LearningResource.access_label == "direct",
                    LearningResource.skill_tags.any(ResourceSkillTag.skill_id.in_(skill_ids)),
                )
            )
            .order_by(
                # Persian first, then quality
                case((LearningResource.language == "fa", 0), else_=1),
                LearningResource.quality_score.desc().nulls_last(),
            )
            .limit(3)
        )
        res = await self.session.execute(query)
        alts = list(res.scalars().all())
        ratings = await self._ratings([a.id for a in alts])
        return [self._to_response_schema(a, ratings) for a in alts]

    async def alternatives(self, resource_id: UUID) -> list[LearningResourceResponse]:
        """Directly accessible resources for the same skills."""
        resource = await self.session.scalar(
            select(LearningResource)
            .options(selectinload(LearningResource.skill_tags))
            .where(LearningResource.id == resource_id)
        )
        if resource is None:
            raise not_found("resource")
        return await self._find_accessible_alternatives(resource)

    async def saved(self, user_id: str) -> list[LearningResourceResponse]:
        rows = await self.session.scalars(
            select(LearningResource)
            .join(UserResourceAction, UserResourceAction.resource_id == LearningResource.id)
            .where(UserResourceAction.user_id == user_id, UserResourceAction.is_saved.is_(True))
            .options(selectinload(LearningResource.provider), selectinload(LearningResource.skill_tags))
            .order_by(UserResourceAction.updated_at.desc())
        )
        resources = list(rows.all())
        ratings = await self._ratings([r.id for r in resources])
        return [self._to_response_schema(r, ratings) for r in resources]

    async def save_resource(self, user_id: str, resource_id: UUID, is_saved: bool, plan: Plan) -> ResourceActionResponse:
        resource, action = await self._action(user_id, resource_id)
        if is_saved and not action.is_saved:
            limit = plan.cap("resource_saves")
            count = await self.session.scalar(
                select(func.count(UserResourceAction.id)).where(
                    UserResourceAction.user_id == user_id, UserResourceAction.is_saved.is_(True)
                )
            )
            if (count or 0) >= limit:
                raise Problem(403, "save-limit-reached", f"The plan allows {limit} saved resources", limit=limit)
        action.is_saved = is_saved
        return await self._done(resource, action)

    async def rate_resource(self, user_id: str, resource_id: UUID, rating: int) -> ResourceActionResponse:
        """People's ratings are shown beside the editorial score and never replace it."""
        resource, action = await self._action(user_id, resource_id)
        action.rating = rating
        return await self._done(resource, action)

    async def report_broken_resource(
        self, user_id: str, resource_id: UUID, reason: str | None = None
    ) -> ResourceActionResponse:
        resource, action = await self._action(user_id, resource_id)
        if not action.reported_broken:
            action.reported_broken = True
            action.broken_reason = reason
            resource.broken_reports_count += 1
            if resource.broken_reports_count >= self.BROKEN_THRESHOLD and resource.status == "active":
                resource.status = "broken"
        return await self._done(resource, action)

    async def _action(self, user_id: str, resource_id: UUID) -> tuple[LearningResource, UserResourceAction]:
        resource = await self.session.scalar(
            select(LearningResource).where(LearningResource.id == resource_id).with_for_update()
        )
        if resource is None:
            raise not_found("resource")
        await lock_person(self.session, user_id)
        action = await self.session.scalar(
            select(UserResourceAction).where(
                UserResourceAction.user_id == user_id, UserResourceAction.resource_id == resource_id
            )
        )
        if action is None:
            action = UserResourceAction(
                user_id=user_id, resource_id=resource_id, is_saved=False, reported_broken=False
            )
            self.session.add(action)
        return resource, action

    async def _done(self, resource: LearningResource, action: UserResourceAction) -> ResourceActionResponse:
        await self.session.commit()
        return ResourceActionResponse(
            resource_id=resource.id,
            is_saved=action.is_saved,
            rating=action.rating,
            reported_broken=action.reported_broken,
            broken_reports_count=resource.broken_reports_count,
            status=resource.status,
        )

    async def _ratings(self, ids: list[UUID]) -> dict[UUID, tuple[float, int]]:
        rows = await self.session.execute(
            select(
                UserResourceAction.resource_id,
                func.avg(UserResourceAction.rating),
                func.count(UserResourceAction.rating),
            )
            .where(UserResourceAction.resource_id.in_(ids), UserResourceAction.rating.is_not(None))
            .group_by(UserResourceAction.resource_id)
        )
        return {resource_id: (round(float(average), 2), count) for resource_id, average, count in rows.all()}

    def _to_response_schema(
        self, res: LearningResource, ratings: dict[UUID, tuple[float, int]]
    ) -> LearningResourceResponse:
        """Serialize LearningResource ORM to Pydantic response."""
        skill_ids = [tag.skill_id for tag in res.skill_tags]

        return LearningResourceResponse(
            id=res.id,
            provider_id=res.provider_id,
            provider_name=res.provider.name if res.provider else None,
            provider_name_en=res.provider.name_en if res.provider else None,
            source=res.source,
            teacher=res.teacher,
            source_rating=res.source_rating,
            source_ratings_count=res.source_ratings_count,
            duration_minutes=res.duration_minutes,
            title=res.title,
            url=res.url,
            language=res.language,
            format=res.format,
            duration_hours=res.duration_hours,
            price_toman=res.price_toman,
            price_usd=res.price_usd,
            is_free=is_free(res),
            level=res.level,
            last_checked=res.last_checked,
            access_label=res.access_label,
            is_affiliate=res.is_affiliate,
            quality_score=res.quality_score,
            community_rating=ratings.get(res.id, (None, 0))[0],
            ratings_count=ratings.get(res.id, (None, 0))[1],
            status=res.status,
            broken_reports_count=res.broken_reports_count,
            skill_ids=skill_ids,
        )
