"""What a source is, and the facts it may give."""

import html
import json
import re
from collections.abc import AsyncIterator, Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Literal, Protocol
from uuid import UUID

from masir_api.models import Skill
from masir_api.services.normalizer import TextNormalizer
from masir_api.sources.http import Reader
from masir_api.sources.words import WORDS

Level = Literal["beginner", "intermediate", "advanced"]
PRICE_AGE = timedelta(days=30)


@dataclass(frozen=True)
class Course:
    title: str
    url: str
    external_id: str
    language: str
    format: str
    teacher: str | None = None
    minutes: int | None = None
    level: Level | None = None
    price_toman: int | None = None
    price_usd: float | None = None
    rating: float | None = None
    ratings: int | None = None
    about: str = ""  # words of the site that say what it teaches; used to find the skills, not stored


@dataclass(frozen=True)
class Exercise:
    title: str
    url: str
    external_id: str
    level: Literal["easy", "medium", "hard"] | None
    solved: int | None
    tried: int | None
    topic: str


class Matcher:
    """Finds the skills a title is about by whole words, so "Go" is not found in "good"."""

    def __init__(self, skills: Iterable[Skill]) -> None:
        self.words = {
            skill.id: {plain(word) for word in WORDS.get(skill.name_en, (skill.name_en, skill.name_fa))} for skill in skills
        }

    def find(self, text: str) -> list[UUID]:
        within = f" {plain(text)} "
        return [skill for skill, words in self.words.items() if any(f" {word} " in within for word in words)]


def plain(text: str) -> str:
    """One spelling for search: Persian letters, digits, no half-spaces and no signs except those of C++ and C#."""
    text = TextNormalizer.normalize(text).replace("\u200c", " ")
    return re.sub(r"\s+", " ", re.sub(r"[^\w+#]|_", " ", text)).strip()


@dataclass
class Visit:
    """One reading of a source: what it may open, and what it saw."""

    reader: Reader
    matcher: Matcher
    known: dict[str, datetime]  # address of a stored course: when its page was last read
    pages: int  # how many single pages may still be opened
    etag: str | None = None
    modified: str | None = None
    listed: set[str] = field(default_factory=set)  # every address the site lists now
    unchanged: bool = False
    whole: bool = True  # False when the page budget ran out before the end

    def due(self, url: str, changed: datetime | None) -> bool:
        """Should this single page be opened now? Counts it when so."""
        read = self.known.get(url)
        if read and datetime.now(UTC) - read < PRICE_AGE and not (changed and changed > read):
            return False
        if self.pages <= 0:
            self.whole = False
            return False
        self.pages -= 1
        return True


class Source(Protocol):
    key: str
    names: tuple[str, str]  # Persian, English
    website: str

    def courses(self, visit: Visit) -> AsyncIterator[Course]: ...

    def exercises(self, visit: Visit) -> AsyncIterator[Exercise]: ...


async def nothing(visit: Visit) -> AsyncIterator[Any]:
    """A source without exercises."""
    return
    yield


def linked_data(page: str) -> list[dict[str, Any]]:
    """The schema.org objects of a page. A broken block is skipped."""
    found: list[dict[str, Any]] = []
    for block in re.findall(r"(?is)<script[^>]*application/ld\+json[^>]*>(.*?)</script>", page):
        try:
            data = json.loads(block, strict=False)
        except ValueError:
            continue
        for item in data if isinstance(data, list) else [data]:
            if isinstance(item, dict):
                found += [part for part in item.get("@graph") or [item] if isinstance(part, dict)]
    return found


def is_a(item: dict[str, Any], kind: str) -> bool:
    types = item.get("@type")
    return kind in (types if isinstance(types, list) else [types])


def words_of(page: str) -> str:
    """What a reader sees, on one line."""
    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text)))


def clean(text: Any, limit: int = 300) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(text or "")))).strip()[:limit]


LEVELS: tuple[tuple[Level, tuple[str, ...]], ...] = (
    ("advanced", ("پیشرفته", "حرفه ای", "advanced", "expert")),
    ("intermediate", ("متوسط", "تکمیلی", "intermediate")),
    ("beginner", ("مقدماتی", "مبتدی", "مبتدیان", "مبانی", "از صفر", "beginner", "introduction", "fundamentals", "get started")),
)


def level_of(title: str) -> Level | None:
    """Only what the title itself says. A title that names two levels says none."""
    within = f" {plain(title)} "
    said: list[Level] = [level for level, words in LEVELS if any(f" {plain(word)} " in within for word in words)]
    return said[0] if len(said) == 1 else None


def whole_number(value: Any, low: int = 0, high: int = 10**9) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int | float) or not low <= value <= high or value != int(value):
        return None
    return int(value)


def rating_of(item: dict[str, Any]) -> tuple[float | None, int | None]:
    """A mean on the site's five-point scale with the number of people behind it, or neither."""
    given = item.get("aggregateRating")
    if not isinstance(given, dict):
        return None, None
    try:
        mean, best = float(given["ratingValue"]), float(given.get("bestRating") or 5)
        count = int(given.get("ratingCount") or given.get("reviewCount") or 0)
    except (KeyError, TypeError, ValueError):
        return None, None
    return (round(mean, 2), count) if best == 5 and 1 <= mean <= 5 and count > 0 else (None, None)


Build = Callable[[], Source]
