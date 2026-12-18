"""Quera: the courses of its college and the exercises of its public question bank.

robots.txt closes ``/course/`` and ``/dashboard/``, not ``/college`` or ``/problemset``. Of an exercise only the name,
the level, two counts and the address are kept. The same page also lists people who solved something: that part is
not read.

Price: the page data says IRR, but people see the same number with «تومان». It is stored only when that number stands
on the page beside «تومان»; it is the price before a discount.
"""

import json
import re
from collections.abc import AsyncIterator
from typing import Literal

from masir_api.sources.base import Course, Exercise, Visit, clean, is_a, level_of, linked_data, whole_number, words_of
from masir_api.sources.http import Refused
from masir_api.sources.words import TOPICS

COLLEGE = "https://quera.org/college"
BANK = "https://quera.org/problemset/technology/"
ADDRESS = re.compile(r"https://quera\.org/college/landpage/(\d+)/[\w-]+$")
DIGITS = str.maketrans("0123456789,", "۰۱۲۳۴۵۶۷۸۹٬")
EXERCISE_LEVELS: dict[str, Literal["easy", "medium", "hard"]] = {"EASY": "easy", "MEDIUM": "medium", "HARD": "hard"}


class Quera:
    key = "quera"
    names = ("کوئرا", "Quera")
    website = "https://quera.org"

    async def courses(self, visit: Visit) -> AsyncIterator[Course]:
        page = await visit.reader.page(COLLEGE)
        found = read_college(page.text)
        if not found:
            raise Refused("format", "The list of courses has another form")
        for course in found:
            visit.listed.add(course.url)
            yield course

    async def exercises(self, visit: Visit) -> AsyncIterator[Exercise]:
        for topic, words in TOPICS.items():
            if not visit.matcher.find(" . ".join(words)):
                continue  # no role of Masir needs it
            try:
                page = await visit.reader.page(BANK + topic)
            except Refused as refused:
                if refused.code in {"gone", "robots"}:
                    continue
                raise
            for exercise in read_bank(page.text, topic):
                yield exercise


def read_college(page: str) -> list[Course]:
    listing = next((item for item in linked_data(page) if is_a(item, "ItemList")), {})
    text = words_of(page)
    found = []
    for row in listing.get("itemListElement") or []:
        item = row.get("item") if isinstance(row, dict) else None
        if not isinstance(item, dict) or not is_a(item, "Course") or not (title := clean(item.get("name"))):
            continue
        number = ADDRESS.match(url := str(item.get("url") or ""))
        if not number:
            continue
        price = whole_number((item.get("offers") or {}).get("price"))
        shown = price is not None and bool(re.search(rf"(?<!\S){f'{price:,}'.translate(DIGITS)}(?!\S)[\s\d٬٪]*تومان", text))
        found.append(
            Course(
                title=title,
                url=url,
                external_id=number.group(1),
                language="fa",
                format="interactive",
                level=level_of(title),
                price_toman=price if shown else None,
                about=url.rsplit("/", 1)[1].replace("-", " "),
            )
        )
    return found


def read_bank(page: str, topic: str) -> list[Exercise]:
    block = re.search(r'(?s)<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page)
    try:
        rows = json.loads(block.group(1))["props"]["pageProps"]["problems"]["edges"] if block else None
    except (KeyError, TypeError, ValueError):
        rows = None
    if not isinstance(rows, list):
        raise Refused("format", "The question bank has another form")
    found = []
    for row in rows:
        node = row.get("node") or {}
        number, title = str(node.get("pk") or ""), clean(node.get("name"))
        if number.isdigit() and title:
            found.append(
                Exercise(
                    title=title,
                    url=f"https://quera.org/problemset/{number}",
                    external_id=number,
                    level=EXERCISE_LEVELS.get(str(node.get("difficulty"))),
                    solved=whole_number(node.get("solved_count")),
                    tried=whole_number(node.get("tried_count")),
                    topic=topic,
                )
            )
    return found
