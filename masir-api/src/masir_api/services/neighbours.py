"""What the other Resana products offer for a goal: openings, tests and mentors.

Their addresses come from Core's registry and their figures from their own public API, asked when the page is
opened. A product that is not registered or does not answer is left out: no figure is ever made up for it.
Only names of roles and skills leave Masir, never anything about the person.
"""

import asyncio
import time
from collections import Counter
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.core import get_core
from masir_api.core_client import CoreError, path_id
from masir_api.database import release
from masir_api.models import SkillEvidence
from masir_api.schemas.neighbours import Counted, Openings, OpeningSkill, Opportunities, Practice, SkillHelp
from masir_api.services.goal_service import goal_gaps
from masir_api.services.market_service import skill_index
from masir_api.services.normalizer import TextNormalizer
from masir_api.services.readiness_service import owned_goal
from masir_api.services.role_service import RoleService

MAX_SKILLS = 4  # the gaps that matter most; every one costs a request to each product
READ = 100
KEEP_SECONDS = 300
_kept: dict[str, tuple[float, Any]] = {}


async def _read(url: str, params: dict[str, Any]) -> Any:
    """One public answer, kept for five minutes. ``None`` when the product did not answer."""
    key = f"{url}?{urlencode(params)}"
    if (hit := _kept.get(key)) and time.monotonic() < hit[0]:
        return hit[1]
    body = await get_core().public(url, params)
    if body is not None:
        if len(_kept) > 500:
            _kept.clear()
        _kept[key] = (time.monotonic() + KEEP_SECONDS, body)
    return body


async def _address(name: str) -> tuple[str, str] | None:
    """``(web, api)`` of a registered product. The registry gives the API only as the MCP address, ``{api}/mcp/``."""
    if (hit := _kept.get(name)) and time.monotonic() < hit[0]:
        return hit[1]  # type: ignore[no-any-return]
    try:
        item = await get_core().call("GET", f"/products/{path_id('name', name)}")
        web = str(item.get("public_url") or "").rstrip("/")
        api = str((item.get("mcp") or {}).get("url") or "").rstrip("/").removesuffix("/mcp")
        found = (web, api) if web else None
    except CoreError as exc:
        if exc.status != 404:
            return None  # Core is away: ask again next time
        found = None
    _kept[name] = (time.monotonic() + KEEP_SECONDS, found)
    return found


async def milestone_offer() -> str | None:
    """Vitrin reads ``masir.milestone.completed`` itself and adds nothing before the person agrees on this page."""
    vitrin = await _address("vitrin")
    return f"{vitrin[0]}/facts" if vitrin else None


async def addresses() -> dict[str, tuple[str, str] | None]:
    names = ("jaryan", "tavan", "tajrobe", "sohbat")
    return dict(zip(names, await asyncio.gather(*map(_address, names)), strict=True))


async def _counted(product: tuple[str, str] | None, api_path: str, web_path: str, field: str, name: str) -> Counted | None:
    if product is None or not product[1]:
        return None
    body = await _read(f"{product[1]}{api_path}", {field: name, "limit": READ})
    items = body.get("items") if isinstance(body, dict) else None
    if not items:
        return None
    return Counted(
        count=len(items),
        more=len(items) >= READ,
        url=f"{product[0]}{web_path}?{urlencode({field: name})}",
    )


async def _openings(session: AsyncSession, product: tuple[str, str] | None, titles: list[str], wanted: dict[UUID, tuple[str, str]]) -> Openings | None:
    if product is None or not product[1]:
        return None
    answers = await asyncio.gather(
        *(_read(f"{product[1]}/v1/jobs", {"q": title, "page_size": READ, "sort": "date_desc"}) for title in titles)
    )
    read = [(title, body) for title, body in zip(titles, answers, strict=True) if isinstance(body, dict) and "jobs" in body]
    if not read:
        return None
    jobs = {str(job["id"]): job for _, body in read for job in body["jobs"]}
    index = await skill_index(session)
    named: Counter[UUID] = Counter()
    for job in jobs.values():
        known = {index.get(TextNormalizer.normalize(str(name))) for name in job.get("skills") or []}
        named.update(skill.id for skill in known if skill is not None and skill.id in wanted)
    best = max(read, key=lambda pair: int(pair[1].get("total") or 0))[0]
    return Openings(
        count=len(jobs),
        more=any(int(body.get("total") or 0) > READ for _, body in read),
        newest_at=max((job["published_at"] for job in jobs.values()), default=None),
        url=f"{product[0]}/jobs?{urlencode({'q': best})}",
        skills=[
            OpeningSkill(skill_id=skill_id, skill_name_fa=wanted[skill_id][0], skill_name_en=wanted[skill_id][1], count=n)
            for skill_id, n in named.most_common()
        ],
    )


async def role_openings(session: AsyncSession, role_id: str) -> Openings | None:
    """For a visitor who looks at a role: its open postings, without anybody's skills."""
    role = await RoleService(session).role(role_id)
    await release(session)
    return await _openings(session, await _address("jaryan"), list(dict.fromkeys([role.title_fa, role.title_en])), {})


async def _seen(session: AsyncSession, user_id: str, source: str, since: datetime | None = None) -> tuple[int, datetime | None]:
    query = select(func.count(), func.max(SkillEvidence.created_at)).where(
        SkillEvidence.user_id == user_id, SkillEvidence.source == source
    )
    if since:
        query = query.where(SkillEvidence.created_at >= since)
    row = (await session.execute(query)).one()
    return int(row[0]), row[1]


async def opportunities(session: AsyncSession, goal_id: UUID, user_id: str) -> Opportunities:
    goal = await owned_goal(session, goal_id, user_id)
    gaps = await goal_gaps(session, goal_id, user_id)
    missing = [*gaps.essential_gaps, *gaps.bonus_gaps]
    await release(session)
    products = await addresses()
    top = missing[:MAX_SKILLS]
    tests, mentors, openings = await asyncio.gather(
        asyncio.gather(*(_counted(products.get("tavan"), "/v1/tests", "/tests", "q", gap.skill_name_en) for gap in top)),
        asyncio.gather(*(_counted(products.get("tajrobe"), "/v1/mentors", "/mentors", "skill", gap.skill_name_en) for gap in top)),
        _openings(
            session,
            products.get("jaryan"),
            list(dict.fromkeys([goal.role.title_fa, goal.role.title_en])),
            {gap.skill_id: (gap.skill_name_fa, gap.skill_name_en) for gap in missing},
        ),
    )
    practised, last = await _seen(session, user_id, "sohbat_practice", goal.created_at)
    matched, _ = await _seen(session, user_id, "jaryan_match", goal.created_at)
    sohbat = products.get("sohbat")
    return Opportunities(
        checked_at=datetime.now(UTC),
        openings=openings,
        matched_openings=matched,
        skills=[
            SkillHelp(
                skill_id=gap.skill_id, skill_name_fa=gap.skill_name_fa, skill_name_en=gap.skill_name_en, tests=test, mentors=mentor
            )
            for gap, test, mentor in zip(top, tests, mentors, strict=True)
            if test or mentor
        ],
        practice=Practice(url=f"{sohbat[0]}/practice", completed=practised, last_at=last) if sohbat else None,
    )
