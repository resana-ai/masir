"""Microsoft Learn's learning paths: free, at the learner's own pace, with minutes and a level.

The Learn Catalog API is offered for this use under the Microsoft APIs terms, which forbid a general copy: only the
paths that teach a skill of our roles are kept. Microsoft announced that this address would work until June 2026. It
still answered in December 2026; when it stops, the source page says so and the stored rows keep their date.
(Its "courses" are classes with a teacher at a partner, often paid and without a price here, so they are left out.)
"""

import json
from collections.abc import AsyncIterator

from masir_api.sources.base import LEVELS, Course, Visit, clean, nothing, whole_number
from masir_api.sources.http import Refused

LIST = "https://learn.microsoft.com/api/catalog/?type=learningPaths&locale=en-us"
START = "https://learn.microsoft.com/en-us/training/paths/"


class Microsoft:
    key = "microsoft"
    names = ("Microsoft Learn", "Microsoft Learn")
    website = "https://learn.microsoft.com"

    async def courses(self, visit: Visit) -> AsyncIterator[Course]:
        listing = await visit.reader.page(LIST, limit=20_000_000, etag=visit.etag, modified=visit.modified)
        visit.etag, visit.modified, visit.unchanged = listing.etag, listing.modified, listing.unchanged
        if listing.unchanged:
            return
        for course in read(listing.text):
            visit.listed.add(course.url)
            yield course

    exercises = staticmethod(nothing)


def read(text: str) -> list[Course]:
    try:
        rows = json.loads(text)["learningPaths"]
    except (KeyError, TypeError, ValueError) as exc:
        raise Refused("format", "The catalogue has another form") from exc
    known = {level for level, _ in LEVELS}
    found = []
    for row in rows:
        url, title = str(row.get("url") or "").split("?")[0], clean(row.get("title"))
        if not url.startswith(START) or not title:
            continue
        levels = [level for level in row.get("levels") or [] if level in known]
        found.append(
            Course(
                title=title,
                url=url,
                external_id=str(row.get("uid") or url)[:200],
                language="en",
                format="interactive",
                minutes=whole_number(row.get("duration_in_minutes"), 1, 100_000),
                level=levels[0] if len(levels) == 1 else None,
                price_usd=0,
            )
        )
    return found
