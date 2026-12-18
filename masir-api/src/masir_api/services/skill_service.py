"""
Skill taxonomy service providing autocomplete, search, and ESCO integration.

Features:
- Multilingual skill autocomplete (Persian, English, Finglish)
- "I can..." self-assessment statements generation for 0-4 scale
- Skill graph navigation and category organization
- ESCO classification mapping
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import case, delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.core import get_core
from masir_api.core_auth import Principal
from masir_api.core_client import CoreError
from masir_api.errors import Problem, not_found
from masir_api.models import Skill, UserSkill
from masir_api.schemas.skill import (
    ICanStatement,
    ProfileImportResponse,
    ProfileSkillSuggestion,
    SkillAssessmentInfo,
    SkillAutocompleteItem,
    SkillAutocompleteResponse,
    UserSkillAssessmentItem,
    UserSkillResponse,
)
from masir_api.services.anti_spam_service import AntiSpamService
from masir_api.services.market_service import skill_index
from masir_api.services.normalizer import TextNormalizer, has_words, search_words
from masir_api.services.readiness_service import recompute

I_CAN_STATEMENTS_TEMPLATE: dict[int, dict[str, Any]] = {
    0: {
        "statement_fa": "با این مهارت آشنایی یا تجربه‌ای ندارم.",
        "statement_en": "I have no familiarity or practical experience with this skill.",
        "examples": ["تا حالا با آن کار نکرده‌ام"],
    },
    1: {
        "statement_fa": "پایه‌ها را می‌دانم و با کمک دیگران کارهای ساده انجام می‌دهم.",
        "statement_en": "I understand basic concepts and can perform simple tasks with guidance.",
        "examples": ["یک آموزش مقدماتی را تا آخر انجام می‌دهم", "کلمه‌های اصلی را می‌شناسم"],
    },
    2: {
        "statement_fa": "کارهای معمول را خودم و درست انجام می‌دهم.",
        "statement_en": "I can complete routine work tasks independently following standard patterns.",
        "examples": ["مسئله‌های معمول را بدون کمک حل می‌کنم", "یک بخش معمولی کار را خودم می‌سازم"],
    },
    3: {
        "statement_fa": "مسئله‌های سخت را حل می‌کنم و به دیگران هم کمک می‌کنم.",
        "statement_en": "I solve complex challenges, debug edge cases, and mentor others.",
        "examples": ["راه‌حل را از اول طراحی می‌کنم", "خطاهای عجیب را پیدا می‌کنم", "کار دیگران را بررسی می‌کنم"],
    },
    4: {
        "statement_fa": "در شرکت یا حوزهٔ کاری‌ام دیگران از من می‌پرسند و من روش کار را تعیین می‌کنم.",
        "statement_en": "I define industry/org standards, design novel frameworks, and drive strategic architecture.",
        "examples": ["ابزاری می‌سازم که دیگران استفاده می‌کنند", "دربارهٔ روش کار کل گروه تصمیم می‌گیرم", "در همایش‌ها دربارهٔ آن حرف می‌زنم"],
    },
}


class SkillTaxonomyService:
    """Service for searching and navigating the skill taxonomy."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def autocomplete(
        self, query_text: str, limit: int = 10
    ) -> SkillAutocompleteResponse:
        """
        Autocomplete skills using multilingual search and normalization.

        Args:
            query_text: Search query (supports Persian, English, Finglish)
            limit: Maximum results to return (default 10)
        """
        if not query_text or len(query_text.strip()) == 0:
            return SkillAutocompleteResponse(query=query_text, results=[], total=0)

        # Normalize search text
        normalized_query = TextNormalizer.normalize(query_text)
        transliterated = TextNormalizer.transliterate_finglish(query_text)

        if not search_words(query_text):  # signs only
            return SkillAutocompleteResponse(query=query_text, results=[], total=0)
        matching = or_(
            has_words(query_text, Skill.name_fa, Skill.name_en), has_words(transliterated, Skill.name_fa, Skill.name_en)
        )
        total = await self.session.scalar(select(func.count()).select_from(Skill).where(matching)) or 0
        begins = or_(
            Skill.name_fa.startswith(normalized_query, autoescape=True),
            Skill.name_en.istartswith(query_text, autoescape=True),
        )
        query = select(Skill).where(matching).order_by(case((begins, 0), else_=1), Skill.name_en, Skill.id).limit(limit)

        result = await self.session.execute(query)
        skills = result.scalars().all()

        # Convert to autocomplete items
        items = []
        for s in skills:
            # Simple relevance calculation: exact starts_with gets 1.0, contains gets 0.8
            score = 0.8
            if s.name_fa.startswith(normalized_query) or s.name_en.lower().startswith(query_text.lower()):
                score = 1.0

            items.append(
                SkillAutocompleteItem(
                    id=s.id,
                    name_fa=s.name_fa,
                    name_en=s.name_en,
                    category=s.category,
                    level=s.level,
                    relevance_score=score,
                )
            )

        # Sort by relevance score
        items.sort(key=lambda x: x.relevance_score, reverse=True)

        return SkillAutocompleteResponse(
            query=query_text,
            results=items,
            total=total,
        )

    async def get_assessment_info(self, skill_id: UUID) -> SkillAssessmentInfo:
        """The "I can" statements people rate themselves with."""
        skill = await self.session.get(Skill, skill_id)
        if skill is None:
            raise not_found("skill")

        statements = []
        for level, template in I_CAN_STATEMENTS_TEMPLATE.items():
            statements.append(
                ICanStatement(
                    level=level,
                    statement_fa=template["statement_fa"],
                    statement_en=template["statement_en"],
                    examples=template["examples"],
                )
            )

        return SkillAssessmentInfo(
            skill_id=skill.id,
            skill_name_fa=skill.name_fa,
            skill_name_en=skill.name_en,
            statements=statements,
        )


def user_skill_response(row: UserSkill) -> UserSkillResponse:
    return UserSkillResponse(
        id=row.id,
        skill_id=row.skill_id,
        skill_name_fa=row.skill.name_fa,
        skill_name_en=row.skill.name_en,
        category=row.skill.category,
        level=row.level,
        level_description_fa=row.level_description_fa,
        level_description_en=row.level_description_en,
        source=row.source,
        evidence_url=row.evidence_url,
        assessed_at=row.assessed_at,
    )


async def my_skills(session: AsyncSession, user_id: str) -> list[UserSkillResponse]:
    rows = await session.scalars(
        select(UserSkill)
        .where(UserSkill.user_id == user_id)
        .options(selectinload(UserSkill.skill))
        .order_by(UserSkill.assessed_at.desc())
        .execution_options(populate_existing=True)
    )
    return [user_skill_response(row) for row in rows.all()]


async def assess_skills(session: AsyncSession, user_id: str, items: list[UserSkillAssessmentItem]) -> None:
    """The person's own rating. It never claims to come from a profile or a badge. The caller commits."""
    wanted = {item.skill_id: item for item in items}
    known = await session.scalars(select(Skill.id).where(Skill.id.in_(wanted)))
    if len(known.all()) != len(wanted):
        raise not_found("skill")
    for skill_id, item in wanted.items():
        values = {
            "level": item.level,
            "source": "manual",
            "evidence_url": str(item.evidence_url) if item.evidence_url else None,
            "assessed_at": datetime.now(UTC),
        }
        await session.execute(
            insert(UserSkill)
            .values(user_id=user_id, skill_id=skill_id, **values)
            .on_conflict_do_update(constraint="uq_user_skill", set_=values)
        )
    await AntiSpamService(session).record_user_response(user_id)
    await recompute(session, user_id)


async def remove_skill(session: AsyncSession, user_id: str, skill_id: UUID) -> None:
    removed = await session.execute(
        delete(UserSkill).where(UserSkill.user_id == user_id, UserSkill.skill_id == skill_id).returning(UserSkill.id)
    )
    if removed.first() is None:
        raise not_found("skill")
    await recompute(session, user_id)


async def profile_suggestions(session: AsyncSession, principal: Principal) -> ProfileImportResponse:
    """Skills named on the person's Resana profile, read with their own token.

    The profile lists names without levels, so nothing is saved here: the person rates each skill first.
    """
    try:
        profile = await get_core().as_person(principal.token, "/me/network-profile")
    except CoreError as exc:
        if exc.status == 404:
            return ProfileImportResponse(suggestions=[], unmatched=[])
        if exc.status == 403:
            raise Problem(403, "consent-required", "Allow Masir to read your Resana profile first") from exc
        raise
    index = await skill_index(session)
    names = [str(name) for name in profile.get("skills") or []]
    found = {name: index.get(TextNormalizer.normalize(name)) for name in names}
    matched = {skill.id: skill for skill in found.values() if skill}
    return ProfileImportResponse(
        suggestions=[
            ProfileSkillSuggestion(skill_id=s.id, skill_name_fa=s.name_fa, skill_name_en=s.name_en)
            for s in matched.values()
        ],
        unmatched=[name for name, skill in found.items() if skill is None],
    )
