"""What each source gives, what it leaves out, and how carefully a page is opened."""

from pathlib import Path

import httpx
import pytest

from masir_api.models import Skill
from masir_api.services.normalizer import search_words, squeezed
from masir_api.sources import faradars, maktabkhooneh, microsoft, quera
from masir_api.sources.base import Matcher, level_of
from masir_api.sources.http import Guarded, Reader, Refused
from masir_api.sources.robots import Robots

SAMPLES = Path(__file__).parents[1] / "samples"
PUBLIC = "93.184.216.34"


def sample(name: str) -> str:
    return (SAMPLES / name).read_text()


def test_a_maktabkhooneh_course_gives_only_what_it_states() -> None:
    url = "https://maktabkhooneh.org/course/آموزش-پایتون-mk100/"
    page = sample("maktabkhooneh-course.html")
    course = maktabkhooneh.read(page, url)
    assert course is not None
    assert (course.title, course.teacher, course.external_id) == ("آموزش پایتون مقدماتی", "سارا نمونه", "mk100")
    assert (course.price_toman, course.minutes, course.level) == (279650, 780, "beginner")
    assert (course.rating, course.ratings, course.language) == (4.5, 33, "fa")
    # two statements about the length that differ, a paid course without a price, a mean without voters
    odd = page.replace("PT13H", "PT0S").replace("279650", "0").replace('"ratingCount": 33', '"ratingCount": 0').replace('"reviewCount": 33', '"reviewCount": 0')
    course = maktabkhooneh.read(odd, url)
    assert course is not None
    assert (course.price_toman, course.minutes, course.rating, course.ratings) == (None, None, None, None)
    assert maktabkhooneh.read("<html>no data</html>", url) is None


def test_quera_prices_need_the_word_toman_beside_them() -> None:
    first, second = quera.read_college(sample("quera-college.html"))  # the closed /course/ address is left out
    assert (first.price_toman, first.level, first.external_id) == (3999000, "beginner", "12547")
    assert second.price_toman is None
    told = sample("quera-college.html").replace("<b>۱٬۹۹۹٬۵۰۰</b>", "دلار و <b>۱٬۹۹۹٬۵۰۰</b>")
    assert quera.read_college(told)[0].price_toman is None  # words between: the unit may belong to another number


def test_an_exercise_has_a_name_a_level_and_an_address_and_no_people() -> None:
    rows = quera.read_bank(sample("quera-bank.html"), "python")
    assert [(r.title, r.level, r.solved) for r in rows] == [
        ("جمع دو عدد", "easy", 90210),
        ("سوراخ موش", "hard", 420),
        ("تمرین بی‌سطح", None, None),
    ]
    assert rows[0].url == "https://quera.org/problemset/3408"
    assert "somebody" not in repr(rows)
    with pytest.raises(Refused, match="another form"):
        quera.read_bank("<html></html>", "python")


def test_microsoft_paths_are_free_and_say_their_minutes() -> None:
    first, second, _ = microsoft.read(sample("microsoft.json"))
    assert first.url == "https://learn.microsoft.com/en-us/training/paths/python-first-steps/"  # without the tracking mark
    assert (first.minutes, first.level, first.price_usd) == (102, "beginner", 0)
    assert second.level is None  # two levels are no level
    with pytest.raises(Refused, match="another form"):
        microsoft.read("<html>moved</html>")


def test_faradars_gives_its_free_videos_only() -> None:
    (video,) = faradars.read(sample("faradars.xml"))
    assert (video.title, video.minutes, video.price_toman) == ("متغیر در پایتون چیست؟", 19, 0)


def test_the_level_is_the_one_in_the_title() -> None:
    assert level_of("آموزش پیشرفته پایتون") == "advanced"
    assert level_of("پایتون از مقدماتی تا پیشرفته") is None
    assert level_of("آموزش پایتون") is None


def test_a_skill_is_found_by_whole_words() -> None:
    go = Skill(name_en="Go Language & Concurrency", name_fa="زبان گو")
    react = Skill(name_en="React 19 & State Management", name_fa="ری‌اکت")
    own = Skill(name_en="Beekeeping", name_fa="زنبورداری")
    for number, skill in enumerate((go, react, own)):
        skill.id = number  # type: ignore[assignment]
    matcher = Matcher([go, react, own])
    assert matcher.find("آموزش زبان Go") == [0]
    assert matcher.find("گوگل و گوشی، good going") == []
    assert matcher.find("آموزش ری‌اکت") == matcher.find("آموزش ری اکت") == [1]
    assert matcher.find("زنبورداري") == [2]  # the Arabic letter


def test_persian_spellings_meet() -> None:
    title = squeezed("آموزش برنامه‌نویسی با پایتون")
    for asked in ("برنامه نویسی", "برنامه‌نویسی", "برنامهنویسي", "آموزش پایتون", "اموزش"):
        assert all(word in title for word in search_words(asked)), asked


ROBOTS = """
User-agent: BadBot
Disallow: /
User-agent: *
Disallow: /product/
Disallow: /*?s=*
Disallow: */teacher-info
Disallow: /files/*.pdf$
Allow: /product/free
Crawl-delay: 3
"""


def test_robots_rules_with_stars() -> None:
    rules = Robots(ROBOTS, "MasirCatalogue")
    assert rules.delay == 3
    for path, allowed in {
        "/videos/1": True,
        "/product/1": False,
        "/product/free/1": True,
        "/?s=python": False,
        "/x/teacher-info": False,
        "/files/a.pdf": False,
        "/files/a.pdf?x=1": True,
    }.items():
        assert rules.allows(path) is allowed, path
    assert not Robots(ROBOTS, "BadBot").allows("/videos/1")
    assert not Robots("User-agent: masircatalogue\nDisallow: /", "MasirCatalogue").allows("/a")
    assert Robots("", "MasirCatalogue").allows("/a")


def web(pages: dict[str, httpx.Response]) -> tuple[httpx.MockTransport, list[httpx.Request]]:
    asked: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request)
        return pages.get(request.url.path, httpx.Response(404))

    return httpx.MockTransport(answer), asked


async def test_a_page_is_opened_as_a_named_reader_at_the_checked_address() -> None:
    inner, asked = web({"/a": httpx.Response(200, text="hello", headers={"etag": '"1"'})})

    async def resolver(_: str) -> list[str]:
        return [PUBLIC]

    reader = Reader(Guarded(resolver, inner), pause=0)
    page = await reader.page("https://site.example/a")
    await reader.aclose()
    assert (page.text, page.etag) == ("hello", '"1"')
    assert [request.url.path for request in asked] == ["/robots.txt", "/a"]
    for request in asked:
        assert request.url.host == PUBLIC
        assert request.headers["host"] == "site.example"
        assert request.extensions["sni_hostname"] == "site.example"
        assert request.headers["user-agent"].startswith("MasirCatalogue/")
        assert "authorization" not in request.headers


@pytest.mark.parametrize("address", ["127.0.0.1", "10.0.0.8", "169.254.169.254", "::1", "fd00::1", "100.64.0.1"])
async def test_our_own_network_is_out_of_reach(address: str) -> None:
    inner, asked = web({})

    async def resolver(_: str) -> list[str]:
        return [PUBLIC, address]  # one bad address is enough

    reader = Reader(Guarded(resolver, inner), pause=0)
    with pytest.raises(Refused) as refused:
        await reader.page("https://site.example/a")
    assert refused.value.code == "address"
    assert asked == []
    for url in ("http://site.example/a", "https://site.example:8443/a"):
        with pytest.raises(Refused):
            await reader.page(url)
    assert asked == []


async def test_what_a_reader_refuses() -> None:
    pages = {
        "/robots.txt": httpx.Response(200, text="User-agent: *\nDisallow: /closed"),
        "/big": httpx.Response(200, text="x" * 5000),
        "/away": httpx.Response(302, headers={"location": "/closed/page"}),
        "/loop": httpx.Response(302, headers={"location": "/loop"}),
        "/error": httpx.Response(500),
        "/same": httpx.Response(304),
    }
    reader = Reader(web(pages)[0], pause=0)
    for path, code in {
        "/closed": "robots",
        "/away": "robots",
        "/big": "too-large",
        "/none": "gone",
        "/loop": "status",
        "/error": "status",
    }.items():
        with pytest.raises(Refused) as refused:
            await reader.page(f"https://site.example{path}", limit=1000)
        assert refused.value.code == code, path
    assert (await reader.page("https://site.example/same", etag='"1"')).unchanged
    broken = Reader(web({"/robots.txt": httpx.Response(503)})[0], pause=0)
    with pytest.raises(Refused) as refused:  # a site that cannot say its rules is not read
        await broken.page("https://site.example/a")
    assert refused.value.code == "unreachable"


async def test_there_is_time_between_two_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    waits: list[float] = []

    async def sleep(seconds: float) -> None:
        waits.append(seconds)

    monkeypatch.setattr("masir_api.sources.http.asyncio.sleep", sleep)
    reader = Reader(web({"/a": httpx.Response(200, text="a")})[0])
    await reader.page("https://site.example/a")
    await reader.page("https://site.example/a")
    assert len(waits) == 2
    assert all(0.9 < wait <= 1 for wait in waits)
