"""Faradars, only as far as its robots.txt allows: ``/product/`` is closed, so its paid courses are not read at all.

The list it publishes for search engines holds the title, length and tags of its free videos. No page is opened. The
sitemap format gives the length in seconds.
"""

import html
import re
from collections.abc import AsyncIterator

from masir_api.sources.base import Course, Visit, clean, level_of, nothing
from masir_api.sources.http import Refused

LIST = "https://faradars.org/sitemap_product1.xml"
FREE = "آموزش‌های فرادرسی رایگان"
ENTRY = re.compile(r"(?s)<url>(.*?)</url>")
ADDRESS = re.compile(r"<loc>\s*(https://faradars\.org/videos/[\w-]+-(fvtgs\d+))\s*</loc>")
TITLE = re.compile(r"(?s)<video:title>(.*?)</video:title>")
SECONDS = re.compile(r"<video:duration>\s*(\d+)\s*</video:duration>")
TAG = re.compile(r"<video:tag>(.*?)</video:tag>")
NOTE = re.compile(r"\s*\([^()]*رایگان[^()]*\)\s*$")


class Faradars:
    key = "faradars"
    names = ("فرادرس", "Faradars")
    website = "https://faradars.org"

    async def courses(self, visit: Visit) -> AsyncIterator[Course]:
        listing = await visit.reader.page(LIST, limit=40_000_000, etag=visit.etag, modified=visit.modified)
        visit.etag, visit.modified, visit.unchanged = listing.etag, listing.modified, listing.unchanged
        if listing.unchanged:
            return
        for course in read(listing.text):
            visit.listed.add(course.url)
            yield course
        if not visit.listed:
            raise Refused("format", "The list of videos has another form")

    exercises = staticmethod(nothing)


def read(text: str) -> list[Course]:
    found = []
    for entry in ENTRY.findall(text):
        address, title, seconds = ADDRESS.search(entry), TITLE.search(entry), SECONDS.search(entry)
        tags = [html.unescape(tag).strip() for tag in TAG.findall(entry)]
        if not address or not title or FREE not in tags:
            continue
        name = NOTE.sub("", clean(title.group(1)))
        found.append(
            Course(
                title=name,
                url=address.group(1),
                external_id=address.group(2),
                language="fa",
                format="video",
                minutes=max(1, round(int(seconds.group(1)) / 60)) if seconds and int(seconds.group(1)) else None,
                level=level_of(name),
                price_toman=0,
            )
        )
    return found
