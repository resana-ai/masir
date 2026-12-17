"""Read what one page says about itself, when a person pastes its address. Nothing is stored here."""

import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.database import release
from masir_api.errors import Problem
from masir_api.models import LearningResource
from masir_api.schemas.course import LinkFacts
from masir_api.sources.base import clean, is_a, linked_data
from masir_api.sources.http import Reader, Refused

# Terms that forbid reading by a program, whatever robots.txt says
CLOSED_HOSTS = ("coursera.org",)
KINDS = {"Course": "video", "LearningResource": "text", "Book": "book", "Article": "text", "TechArticle": "text", "VideoObject": "video"}
WHY = {
    "address": "This address is not a public web page",
    "robots": "The site asks programs not to read this page",
    "closed": "The terms of this site do not allow reading it by a program",
    "gone": "There is no page at this address",
    "too-large": "The page is too large to read",
}


def make_reader() -> Reader:
    return Reader(pause=0)


async def read_link(session: AsyncSession, url: str) -> LinkFacts:
    known = await session.scalar(select(LearningResource.id).where(LearningResource.url == url).limit(1))
    await release(session)
    host = re.sub(r"^www\.", "", url.split("/")[2].lower().split(":")[0])
    if any(host == closed or host.endswith(f".{closed}") for closed in CLOSED_HOSTS):
        raise _refused("closed")
    reader = make_reader()
    try:
        page = await reader.page(url)
    except Refused as refused:
        raise _refused(refused.code) from refused
    finally:
        await reader.aclose()
    items = linked_data(page.text)
    kind, item = next(((k, i) for k in KINDS for i in items if is_a(i, k)), ("", {}))
    heading = re.search(r"(?is)<title[^>]*>(.*?)</title>", page.text)
    return LinkFacts(
        url=url,
        title=clean(item.get("name") or item.get("headline") or (heading.group(1) if heading else ""), 255) or None,
        author=_name(item) or None,
        format=KINDS.get(kind),
        minutes=_minutes(item),
        already=known,
    )


def _refused(code: str) -> Problem:
    return Problem(422, "link-not-read", WHY.get(code, "The page did not answer"), reason=code if code in WHY else "unreachable")


def _name(item: dict[str, Any]) -> str:
    run = item.get("hasCourseInstance")
    run = run[0] if isinstance(run, list) and run else run
    for holder in (item, run if isinstance(run, dict) else {}):
        for field in ("author", "instructor"):
            person = holder.get(field)
            person = person[0] if isinstance(person, list) and person else person
            if name := clean(person.get("name") if isinstance(person, dict) else person, 200):
                return name
    return ""


def _minutes(item: dict[str, Any]) -> int | None:
    """Only a length in the ISO form, which names its unit."""
    match = re.fullmatch(r"PT(?:(\d{1,4})H)?(?:(\d{1,4})M)?(?:\d+S)?", str(item.get("timeRequired") or item.get("duration") or ""))
    total = int(match.group(1) or 0) * 60 + int(match.group(2) or 0) if match else 0
    return total or None
