"""Search over 130 courses: the whole catalogue, every spelling, filters together, and the same for the assistant."""

from time import perf_counter
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text

from masir_api.database import session_scope
from masir_api.models import LearningResource, Role, Skill
from tests.integration.test_mcp_server import ok
from tests.support import Catalogue, agent

RARE = "آموزش برنامه‌نويسي كاربردي ۱۲۳"


@pytest.fixture
async def rare(catalogue: Catalogue) -> str:
    """One course whose title sorts last, behind 129 others."""
    ident = uuid4()
    async with session_scope() as session:
        provider = (await session.get_one(LearningResource, catalogue.resources["SQL"])).provider_id
        for n in range(129):
            session.add(
                LearningResource(
                    id=uuid4(),
                    provider_id=provider,
                    title=f"Course {n:03} about welding",
                    url=f"https://school.example/w/{n}",
                    price_toman=n * 10_000,
                    language="fa" if n % 2 else "en",
                    level="beginner",
                )
            )
        session.add(
            LearningResource(
                id=ident,
                provider_id=provider,
                title=RARE,
                teacher="آرش كاظمي",
                url="https://school.example/rare",
                language="en",
            )
        )
        session.add(Skill(id=uuid4(), name_fa="آزمون نرم‌افزار", name_en="Software testing", category="data"))
        session.add(Role(id=uuid4(), slug="tester", title_fa="آزمون‌گر نرم‌افزار", title_en="Tester", level="mid", category="data"))
        await session.commit()
    return str(ident)


async def found(client: httpx.AsyncClient, **asked: object) -> tuple[int, list[str]]:
    answer = await client.get("/api/v1/resources", params=asked)  # type: ignore[arg-type]
    assert answer.status_code == 200, answer.text
    return answer.json()["total"], [course["id"] for course in answer.json()["resources"]]


SPELLINGS = [
    "برنامه‌نویسی",
    "برنامه نویسی",
    "برنامهنویسی",
    "نویس",
    "اموزش 123",
    "آموزش ۱۲۳",
    "کاربردی",
    "ارش کاظمی",
]


@pytest.mark.parametrize("words", SPELLINGS)
async def test_a_course_of_the_last_page_is_found_in_every_spelling(
    client: httpx.AsyncClient, rare: str, words: str
) -> None:
    assert rare in (await found(client, q=words))[1]


async def test_filters_together_over_all_pages(client: httpx.AsyncClient, rare: str) -> None:
    asked = {"q": "WELDING course", "language": "fa", "max_price": 1_000_000, "level": "beginner", "sort": "cheapest"}
    total, first = await found(client, **asked, page_size=40)
    _, second = await found(client, **asked, page_size=40, page=2)
    assert (total, len(first), len({*first, *second})) == (50, 40, 50)


async def test_signs_find_nothing_and_break_nothing(client: httpx.AsyncClient, rare: str) -> None:
    for signs in ("%", "_", "'; --", "(*)", "\\"):
        assert await found(client, q=signs) == (0, []), signs
        assert (await client.get("/api/v1/roles", params={"q": signs})).json()["roles"] == []
        assert (await client.get("/api/v1/exercises", params={"q": signs})).json()["total"] == 0


async def test_ten_thousand_courses_are_searched_in_under_a_second(client: httpx.AsyncClient, rare: str) -> None:
    """The rows are copied in the database, so that only the search is measured."""
    async with session_scope() as session:
        kept = ("id", "search_text", "title", "url", "external_id")
        names = ", ".join(f'"{c.name}"' for c in LearningResource.__table__.columns if c.name not in kept)
        await session.execute(
            text(
                f"INSERT INTO api.learning_resources (id, search_text, title, url, {names}) "
                f"SELECT gen_random_uuid(), 'filler' || md5(n::text), 'Filler ' || n, 'https://f.example/' || n, {names} "
                "FROM api.learning_resources r, generate_series(1, 10000) n WHERE r.id = CAST(:id AS uuid)"
            ),
            {"id": rare},
        )
        await session.commit()
        # what autovacuum does in the background: new entries leave the waiting list of the index
        await session.execute(text("SELECT gin_clean_pending_list('api.ix_learning_resources_search_text'::regclass)"))
        await session.execute(text("ANALYZE api.learning_resources"))
        asked = "EXPLAIN SELECT id FROM api.learning_resources WHERE search_text LIKE '%کاربردی%'"
        plan = "\n".join((await session.scalars(text(asked))).all())
    assert "ix_learning_resources_search_text" in plan
    for words, total in (("برنامه نویسی کاربردی", 1), ("filler", 10_000)):
        start = perf_counter()
        assert (await found(client, q=words, sort="cheapest"))[0] == total
        assert perf_counter() - start < 1, words


@pytest.mark.parametrize("words", ["آزمون نرم‌افزار", "ازمون نرم افزار", "نرمافزار", "آزمون"])
async def test_roles_and_skills_are_found_in_every_spelling(client: httpx.AsyncClient, rare: str, words: str) -> None:
    roles = (await client.get("/api/v1/roles", params={"q": words})).json()["roles"]
    assert "tester" in {role["slug"] for role in roles}
    skills = (await client.get("/api/v1/skills", params={"q": words})).json()["results"]
    assert "Software testing" in {skill["name_en"] for skill in skills}


async def test_the_assistant_finds_the_same(client: httpx.AsyncClient, rare: str) -> None:
    said = await ok(client, "find_courses", agent(), query="برنامه نويسي کاربردی")
    assert rare in json_ids(said)


def json_ids(said: dict[str, list[dict[str, str]]]) -> set[str]:
    return {course.get("course_id") or course.get("id", "") for course in said["courses"]}
