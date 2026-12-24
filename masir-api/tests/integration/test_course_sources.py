"""Courses and exercises of other sites: read, found, compared, put into a plan, and finished with a certificate."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx
import pytest
from sqlalchemy import select, update

from masir_api.database import session_scope
from masir_api.models import CourseSource, LabourFigure, LearningResource, WeeklyTask
from masir_api.services import course_link, course_sync, labour_service
from masir_api.sources.http import Reader, Refused
from tests.support import STAFF_SCOPES, Catalogue, auth, new_goal, new_roadmap, week

SAMPLES = Path(__file__).parents[1] / "samples"
COURSE = "https://maktabkhooneh.org/course/آموزش-پایتون-mk100/"


class Web:
    """The course sites, from the saved samples."""

    def __init__(self) -> None:
        self.pages: dict[str, tuple[int, str]] = {
            "maktabkhooneh.org/sitemap/course.xml": (200, self.sample("maktabkhooneh-list.xml")),
            "quera.org/college": (200, self.sample("quera-college.html")),
            "quera.org/problemset/technology/python": (200, self.sample("quera-bank.html")),
            "learn.microsoft.com/api/catalog/": (200, self.sample("microsoft.json")),
            "faradars.org/sitemap_product1.xml": (200, self.sample("faradars.xml")),
        }
        self.course = (200, self.sample("maktabkhooneh-course.html"))
        self.asked: list[str] = []

    @staticmethod
    def sample(name: str) -> str:
        return (SAMPLES / name).read_text()

    def __call__(self, request: httpx.Request) -> httpx.Response:
        where = f"{request.url.host}{request.url.path}"
        self.asked.append(where)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /search")
        status, text = self.course if "/course/" in where else self.pages.get(where, (404, ""))
        return httpx.Response(status, text=text)

    def reader(self) -> Reader:
        return Reader(httpx.MockTransport(self), pause=0)


@pytest.fixture
def web() -> Web:
    return Web()


Client = httpx.AsyncClient


async def switch(client: Client, key: str, on: bool = True) -> httpx.Response:
    return await client.put(
        f"/api/v1/ops/sources/{key}", json={"enabled": on}, headers=auth("negar", scope=STAFF_SCOPES)
    )


async def state(client: Client, key: str) -> dict[str, Any]:
    rows = (await client.get("/api/v1/ops/sources", headers=auth("negar", scope=STAFF_SCOPES))).json()
    return next(row for row in rows if row["key"] == key)


async def again(key: str, **values: Any) -> None:
    async with session_scope() as session:
        await session.execute(update(CourseSource).where(CourseSource.key == key).values(next_at=None, **values))
        await session.commit()


async def find(client: Client, **params: Any) -> list[dict[str, Any]]:
    response = await client.get("/api/v1/resources", params=params)
    assert response.status_code == 200, response.text
    return list(response.json()["resources"])


async def test_nothing_is_read_before_staff_switch_it_on(client: Client, catalogue: Catalogue, web: Web) -> None:
    assert await course_sync.sync_due(web.reader) is None
    assert web.asked == []
    assert (await client.get("/api/v1/course-sources")).json() == []
    assert (await client.put("/api/v1/ops/sources/quera", json={"enabled": True}, headers=auth())).status_code == 403
    assert (await switch(client, "udemy")).status_code == 404
    closed = await switch(client, "coursera")
    assert (closed.status_code, closed.json()["type"].rsplit("/", 1)[1]) == (409, "source-closed")
    assert (await state(client, "coursera"))["status"] == "closed"


async def test_a_source_is_read_slowly_and_shown_with_its_date(client: Client, catalogue: Catalogue, web: Web) -> None:
    await switch(client, "maktabkhooneh")
    assert await course_sync.sync_due(web.reader) == "maktabkhooneh"
    # the guitar course teaches none of our skills, so its page is never opened
    assert len([where for where in web.asked if "/course/" in where]) == 2
    rows = await find(client, source="maktabkhooneh", q="پایتون")
    assert len(rows) == 2  # the sample page answers for both addresses
    (course,) = [row for row in rows if row["url"] == COURSE]
    assert (course["title"], course["url"], course["teacher"]) == ("آموزش پایتون مقدماتی", COURSE, "سارا نمونه")
    assert (course["price_toman"], course["is_free"], course["duration_minutes"], course["duration_hours"]) == (
        279650,
        False,
        780,
        13,
    )
    assert (course["source_rating"], course["source_ratings_count"], course["access_label"]) == (4.5, 33, "unchecked")
    assert course["last_checked"][:10] == datetime.now(UTC).date().isoformat()
    now = await state(client, "maktabkhooneh")
    assert (now["status"], now["courses"], now["error"]) == ("ok", 2, None)
    assert await course_sync.sync_due(web.reader) is None  # once a day
    web.asked.clear()
    await again("maktabkhooneh")
    await course_sync.sync_due(web.reader)
    assert [where for where in web.asked if "/course/" in where] == []  # pages that did not change are not opened again
    (public,) = (await client.get("/api/v1/course-sources")).json()
    assert (public["key"], public["status"]) == ("maktabkhooneh", "ok")
    assert "error" not in public


async def test_stopping_a_site_keeps_its_history_without_advertising_active_updates(
    client: Client, catalogue: Catalogue, web: Web
) -> None:
    await switch(client, "microsoft")
    assert await course_sync.sync_due(web.reader) == "microsoft"
    public = "/api/v1/course-sources"
    (original,) = (await client.get(public)).json()
    assert original["courses"] == 2 and original["status"] == "ok" and original["last_success"]
    web.asked.clear()
    assert (await switch(client, "microsoft", False)).is_success
    held = await state(client, "microsoft")
    assert held["enabled"] is False and held["next_at"] is None and held["status"] == "ok"
    assert (await client.get(public)).json() == [{**original, "status": "stopped"}]
    assert await course_sync.sync_due(web.reader) is None
    assert web.asked == []


async def test_a_daily_limit_leaves_the_rest_for_tomorrow(
    client: Client, catalogue: Catalogue, web: Web, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MASIR_COURSE_PAGES", "1")
    await switch(client, "maktabkhooneh")
    await course_sync.sync_due(web.reader)
    assert ((await state(client, "maktabkhooneh"))["status"], (await state(client, "maktabkhooneh"))["courses"]) == (
        "partial",
        1,
    )
    await again("maktabkhooneh")
    await course_sync.sync_due(web.reader)
    assert ((await state(client, "maktabkhooneh"))["status"], (await state(client, "maktabkhooneh"))["courses"]) == (
        "ok",
        2,
    )


async def test_an_editors_row_is_completed_and_not_doubled(client: Client, catalogue: Catalogue, web: Web) -> None:
    async with session_scope() as session:
        row = await session.get_one(LearningResource, catalogue.resources["Python"])
        row.url = COURSE
        await session.commit()
    await switch(client, "maktabkhooneh")
    await course_sync.sync_due(web.reader)
    (course,) = [row for row in await find(client, page_size=100) if row["url"] == COURSE]
    assert course["id"] == str(catalogue.resources["Python"])
    assert (course["source"], course["quality_score"], course["access_label"]) == ("maktabkhooneh", 4.0, "direct")


async def test_a_course_the_site_took_away_is_not_offered(client: Client, catalogue: Catalogue, web: Web) -> None:
    await switch(client, "microsoft")
    await course_sync.sync_due(web.reader)
    assert len(await find(client, source="microsoft")) == 2  # F# is no skill of our roles
    status, text = web.pages["learn.microsoft.com/api/catalog/"]
    web.pages["learn.microsoft.com/api/catalog/"] = (
        status,
        text.replace("model-power-bi", "model-power-bi-new").replace("learn.power-bi", "learn.power-bi-new"),
    )
    await again("microsoft")
    await course_sync.sync_due(web.reader)
    assert sorted(row["url"].split("/")[-2] for row in await find(client, source="microsoft")) == [
        "model-power-bi-new",
        "python-first-steps",
    ]


async def test_a_source_that_ended_says_stopped_and_keeps_its_date(
    client: Client, catalogue: Catalogue, web: Web
) -> None:
    await switch(client, "microsoft")
    await course_sync.sync_due(web.reader)
    before = (await state(client, "microsoft"))["last_success"]
    for answer, expected in (((410, ""), "stopped"), ((200, "<html>moved</html>"), "stopped"), ((503, ""), "failed")):
        web.pages["learn.microsoft.com/api/catalog/"] = answer
        await again("microsoft")
        await course_sync.sync_due(web.reader)
        now = await state(client, "microsoft")
        assert (now["status"], now["last_success"], now["courses"]) == (expected, before, 2)
        assert now["error"]


async def test_the_switch_and_the_lease(client: Client, catalogue: Catalogue, web: Web) -> None:
    await switch(client, "faradars")
    await again("faradars", lease_until=datetime.now(UTC) + timedelta(minutes=5))
    assert await course_sync.sync_due(web.reader) is None  # another worker is reading it
    await again("faradars", lease_until=None)
    await switch(client, "faradars", on=False)
    assert await course_sync.sync_due(web.reader) is None
    await switch(client, "faradars")
    assert await course_sync.sync_due(web.reader) == "faradars"
    (video,) = await find(client, source="faradars")
    assert (video["is_free"], video["duration_minutes"], video["duration_hours"]) == (True, 19, 1)


async def test_searching_filters_and_orders(client: Client, catalogue: Catalogue, web: Web) -> None:
    for key in ("maktabkhooneh", "quera", "microsoft"):
        await switch(client, key)
        await course_sync.sync_due(web.reader)

    async def titles(**params: Any) -> list[str]:
        return [row["title"] for row in await find(client, page_size=50, **params)]

    assert "Take your first steps with Python" in await titles(q="پایتون")  # by its skill
    assert await titles(q="سارا نمونه", source="maktabkhooneh")  # by its teacher
    assert await titles(q="هیچ‌چیز نیست") == []
    cheap = await find(client, max_price=300_000, sort="cheapest", page_size=50)
    prices = [0 if row["is_free"] else row["price_toman"] for row in cheap]
    assert prices == sorted(prices)
    assert None not in prices  # an unknown price is not a low one
    short = await find(client, max_hours=2, page_size=50)
    assert [row["title"] for row in short] == ["Take your first steps with Python"]
    rated = await find(client, min_rating=4, page_size=50)
    assert {row["source"] for row in rated} == {"maktabkhooneh"}
    assert (await client.get("/api/v1/resources", params={"sort": "paid-first"})).status_code == 422
    ids = [row["id"] for row in (await find(client, page_size=50))[:3]]
    compared = await client.get("/api/v1/resources/compare", params={"ids": ids})
    assert [row["id"] for row in compared.json()] == ids
    assert (await client.get("/api/v1/resources/compare", params={"ids": ids[:1] * 2})).status_code == 422


async def test_practice_for_a_step(client: Client, catalogue: Catalogue, web: Web) -> None:
    await switch(client, "quera")
    await course_sync.sync_due(web.reader)
    found = (await client.get("/api/v1/exercises", params={"skill_id": str(catalogue.skills["Python"])})).json()
    assert (found["total"], found["exercises"][0]["title"], found["exercises"][0]["solved"]) == (3, "جمع دو عدد", 90210)
    hard = (await client.get("/api/v1/exercises", params={"level": "hard", "topic": "python"})).json()["exercises"]
    assert [row["title"] for row in hard] == ["سوراخ موش"]
    roadmap = await new_roadmap(client, await new_goal(client, catalogue))
    url = f"/api/v1/milestones/{roadmap['milestones'][0]['id']}/exercises"
    one = {"exercise_id": hard[0]["id"]}
    assert (await client.post(url, json=one, headers=auth("omid"))).status_code == 404
    for _ in range(2):  # twice is once
        assert len((await client.post(url, json=one, headers=auth())).json()) == 1
    done = (await client.patch(f"{url}/{hard[0]['id']}", json={"done": True}, headers=auth())).json()
    assert done[0]["done_at"]
    assert (await client.patch(f"{url}/{hard[0]['id']}", json={"done": False}, headers=auth())).json()[0][
        "done_at"
    ] is None
    assert (await client.delete(f"{url}/{hard[0]['id']}", headers=auth())).status_code == 204
    assert (await client.get(url, headers=auth())).json() == []
    assert (await client.patch(f"{url}/{hard[0]['id']}", json={"done": True}, headers=auth())).status_code == 404


async def test_a_course_of_the_plan_is_swapped(client: Client, catalogue: Catalogue, web: Web) -> None:
    for key in ("maktabkhooneh", "microsoft"):
        await switch(client, key)
        await course_sync.sync_due(web.reader)
    roadmap = await new_roadmap(client, await new_goal(client, catalogue))
    skill = str(catalogue.skills["Python"])
    step = next(m for m in roadmap["milestones"] if skill in m["skill_ids"])
    await client.get(f"/api/v1/weekly-plans/{week()}", headers=auth())
    url = f"/api/v1/milestones/{step['id']}/courses"
    old = step["learning_resources"][0]["resource_id"]
    options = (await client.get(url, params={"instead_of": old}, headers=auth())).json()
    present = {r["resource_id"] for r in step["learning_resources"]}
    assert all(option["course"]["id"] not in present for option in options)
    # a course that is not in the plan yet, whatever the planner chose
    async with session_scope() as session:
        session.add(
            LearningResource(
                provider_id=(await session.get_one(LearningResource, catalogue.resources["Python"])).provider_id,
                title="Python in Persian",
                url="https://school.example/new",
                language="fa",
                duration_minutes=30,
                price_toman=0,
                skill_tags=[],
            )
        )
        await session.commit()
        new = await session.scalar(select(LearningResource.id).where(LearningResource.title == "Python in Persian"))
    body = {"resource_id": str(new), "instead_of": old}
    assert (await client.post(url, json=body, headers=auth("omid"))).status_code == 404
    changed = await client.post(url, json=body, headers=auth())
    assert changed.status_code == 200, changed.text
    ids = [r["resource_id"] for r in changed.json()["learning_resources"]]
    assert str(new) in ids
    assert old not in ids
    async with session_scope() as session:
        open_tasks = await session.scalars(select(WeeklyTask.resource_id).where(WeeklyTask.status == "pending"))
        assert UUID(old) not in set(open_tasks.all())
    out = await client.delete(f"{url}/{new}", headers=auth())
    assert str(new) not in [r["resource_id"] for r in out.json()["learning_resources"]]
    unknown = {"resource_id": "00000000-0000-0000-0000-000000000000"}
    assert (await client.post(url, json=unknown, headers=auth())).status_code == 404


async def test_a_course_is_followed_to_its_certificate(client: Client, catalogue: Catalogue) -> None:
    start = {"resource_id": str(catalogue.resources["SQL"])}
    first = await client.post("/api/v1/me/library/start", json=start, headers=auth())
    second = await client.post("/api/v1/me/library/start", json=start, headers=auth())
    assert first.status_code == 201, first.text
    assert first.json()["id"] == second.json()["id"]
    url = f"/api/v1/me/library/{first.json()['id']}"
    proof = "https://school.example/certificate/1"
    early = await client.patch(url, json={"certificate_url": proof}, headers=auth())
    assert (early.status_code, early.json()["type"].rsplit("/", 1)[1]) == (409, "not-finished")
    done = (await client.patch(url, json={"progress": 100, "certificate_url": proof}, headers=auth())).json()
    assert (done["certificate_url"], done["finished_at"] is not None) == (proof, True)
    assert (await client.patch(url, json={"certificate_url": "javascript:alert(1)"}, headers=auth())).status_code == 422
    back = (await client.patch(url, json={"progress": 50}, headers=auth())).json()
    assert (back["certificate_url"], back["finished_at"]) == (None, None)


async def test_a_pasted_address_fills_the_form(
    client: Client, catalogue: Catalogue, web: Web, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(course_link, "make_reader", web.reader)
    url = "/api/v1/me/library/read-link"
    read = (await client.post(url, json={"url": COURSE}, headers=auth())).json()
    assert (read["title"], read["author"], read["format"]) == ("آموزش پایتون مقدماتی", "سارا نمونه", "video")
    web.pages["blog.example/post"] = (200, "<title>یک &amp; دو</title><p>text</p>")
    plain = (await client.post(url, json={"url": "https://blog.example/post"}, headers=auth())).json()
    assert (plain["title"], plain["author"], plain["format"], plain["minutes"]) == ("یک & دو", None, None, None)
    for address, reason in {
        "https://www.coursera.org/learn/python": "closed",
        "https://blog.example/search/1": "robots",
        "https://blog.example/none": "gone",
    }.items():
        refused = await client.post(url, json={"url": address}, headers=auth())
        assert (refused.status_code, refused.json()["reason"]) == (422, reason)
    assert not any("coursera" in where for where in web.asked)
    await client.post(url, json={"url": COURSE}, headers=auth())
    assert (await client.post(url, json={"url": COURSE}, headers=auth())).status_code == 429
    assert (await client.get("/api/v1/me/library", headers=auth())).json() == []  # reading stores nothing


RATES = """ref_area,source,indicator,sex,classif1,time,obs_value,obs_status
IRN,BA:675,{code},SEX_T,AGE_YTHADULT_YGE15,2024Q4,{now},
IRN,BA:675,{code},SEX_T,AGE_YTHADULT_YGE15,2024Q3,{before},
IRN,BA:675,{code},SEX_F,AGE_YTHADULT_YGE15,2024Q4,99,
IRN,BA:675,{code},SEX_T,AGE_YTHADULT_YGE15,2024Q2,,
"""


async def test_official_rates_come_with_their_quarter_and_day(client: Client, web: Web) -> None:
    empty = (await client.get("/api/v1/labour-market")).json()
    assert (empty["quarters"], empty["read_at"]) == ([], None)
    broken = False

    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        code = request.url.params["id"].removesuffix("_Q")
        now, before = ("7.319", "7.463") if code.startswith("UNE") else ("40.201", "40.525")
        return httpx.Response(200, text="gone" if broken else RATES.format(code=code, now=now, before=before))

    def reader() -> Reader:
        return Reader(httpx.MockTransport(answer), pause=0)

    assert await labour_service.refresh(reader)
    assert not await labour_service.refresh(reader)  # once a week
    found = (await client.get("/api/v1/labour-market")).json()
    assert found["quarters"] == [
        {"year": 2024, "quarter": 4, "unemployment": 7.319, "participation": 40.201},
        {"year": 2024, "quarter": 3, "unemployment": 7.463, "participation": 40.525},
    ]
    async with session_scope() as session:
        await session.execute(update(LabourFigure).values(read_at=datetime.now(UTC) - timedelta(days=8)))
        await session.commit()
    broken = True
    with pytest.raises(Refused):
        await labour_service.refresh(reader)
    assert len((await client.get("/api/v1/labour-market")).json()["quarters"]) == 2  # the old ones stay, with their day
