"""Maktabkhooneh. Its robots.txt closes the search, not the course pages or the published list of courses.

Price: the page data says IRR, but the number is the one the site shows people with «تومان». On 23 December 2026 five
of five courses agreed: ``FULL``, or ``CONTENT`` where ``FULL`` is 0. That is the price of the day, after a discount.
Hours: stored only when ``timeRequired`` and ``courseWorkload`` say the same.
"""

import re
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from urllib.parse import unquote

from masir_api.sources.base import Course, Visit, clean, is_a, level_of, linked_data, nothing, rating_of, whole_number
from masir_api.sources.http import Refused

LIST = "https://maktabkhooneh.org/sitemap/course.xml"
ENTRY = re.compile(r"<url>\s*<loc>\s*([^<\s]+)\s*</loc>(?:\s*<lastmod>\s*([\d-]{10})[^<]*</lastmod>)?")
NUMBER = re.compile(r"-(mk\d+)/?$")


class Maktabkhooneh:
    key = "maktabkhooneh"
    names = ("مکتب‌خونه", "Maktabkhooneh")
    website = "https://maktabkhooneh.org"

    async def courses(self, visit: Visit) -> AsyncIterator[Course]:
        listing = await visit.reader.page(LIST, limit=12_000_000, etag=visit.etag, modified=visit.modified)
        visit.etag, visit.modified, visit.unchanged = listing.etag, listing.modified, listing.unchanged
        if listing.unchanged:
            return
        rows = ENTRY.findall(listing.text)
        if not rows:
            raise Refused("format", "The list of courses has another form")
        for address, day in rows:
            url = unquote(address)
            if not url.startswith(f"{self.website}/course/") or not NUMBER.search(url):
                continue
            visit.listed.add(url)
            changed = datetime.fromisoformat(day).replace(tzinfo=UTC) if day else None
            if not visit.matcher.find(url.split("/")[4]) or not visit.due(url, changed):
                continue
            try:
                page = await visit.reader.page(address)
            except Refused as refused:
                if refused.code in {"gone", "robots", "too-large"}:
                    continue
                raise
            if course := read(page.text, url):
                yield course

    exercises = staticmethod(nothing)


def read(page: str, url: str) -> Course | None:
    item = next((item for item in linked_data(page) if is_a(item, "Course")), None)
    if item is None or not (title := clean(item.get("name"))):
        return None
    run = _first(item.get("hasCourseInstance"))
    teacher = clean(_first(run.get("instructor")).get("name"), 200) or None
    hours = whole_number(item.get("timeRequired"), 1, 1000)
    rating, ratings = rating_of(item)
    language = item.get("inLanguage")
    number = NUMBER.search(url)
    return Course(
        title=title,
        url=url,
        external_id=number.group(1) if number else "",
        language=language if language in ("fa", "en") else "mixed",
        format="video",
        teacher=teacher,
        minutes=hours * 60 if hours and run.get("courseWorkload") == f"PT{hours}H" else None,
        level=level_of(title),
        price_toman=_price(_first(item.get("offers"))),
        rating=rating,
        ratings=ratings,
        about=unquote(url.split("/")[4]),
    )


def _first(value: Any) -> dict[str, Any]:
    found = value[0] if isinstance(value, list) and value else value
    return found if isinstance(found, dict) else {}


def _price(offer: dict[str, Any]) -> int | None:
    """A paid course without a price says nothing: that is unknown, not free."""
    parts = offer.get("price")
    if not isinstance(parts, dict):
        return None
    full, content = whole_number(parts.get("FULL")), whole_number(parts.get("CONTENT"))
    if full is None or content is None:
        return None
    return full or content or (None if offer.get("category") == "Paid" else 0)
