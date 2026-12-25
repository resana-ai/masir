"""Generated wording is optional and must never override the planner with unsafe copy."""

import json

import pytest

from masir_api.services.ai_writer import _matches_request, _read


@pytest.mark.parametrize(
    ("title", "description"),
    [
        ("x" * 61, "Learn SQL."),
        ("SQL", "x" * 1001),
        (None, "Learn SQL."),
        ("SQL", ["Learn SQL."]),
        (False, "Learn SQL."),
        ("SQL", " "),
        ("SQL", "Try this [resource](mailto:team@example.test)."),
        ("SQL", "Try www．example．com."),
        ("SQL", "Try http\u200bs://example.test."),
        ("SQL", "Visit <a href='example.local'>this link</a>."),
        ("SQL", "Message us at hr@example.test."),
        ("SQL", "You will receive a job offer."),
        ("SQL", "استخدام قطعی در همه‌جا."),
        ("SQL", "Try example.dev/course."),
        ("SQL", "Try [this course](//example.dev)."),
        ("SQL", "Read https://example.com/path"),
        ("SQL", "Guaranteed employment."),
        ("SQL", "You will get the job."),
        ("SQL", "You will earn a higher income."),
        ("SQL", "حتماً شغل می‌گیرید."),
        ("SQL", "بهترین حقوق را خواهید داشت."),
        ("SQL", "Practice joins.\u202e"),
    ],
)
def test_unusable_wording_leaves_the_roadmap_untouched(title: object, description: object) -> None:
    assert _read(json.dumps({"title": title, "description": description})) is None


@pytest.mark.parametrize(
    ("title", "description"),
    [
        ("Queries", "Practise grouping rows in SQL."),
        ("تمرین جست‌وجو", "جست‌وجوی متنی را با PostgreSQL تمرین کنید."),
        ("API design", "Practise writing a handler with Node.js."),
    ],
)
def test_useful_wording_is_kept_in_its_original_language(title: str, description: str) -> None:
    expected = {"title": title, "description": description}
    assert _read(json.dumps(expected)) == expected


@pytest.mark.parametrize(
    ("sentence", "language", "accepted"),
    [
        ("Learn Data analysis.", "en", False),
        ("تحلیل داده را تمرین کنید.", "en", False),
        ("Compare totals and explain one difference.", "fa", False),
        ("یادگیری تحلیل داده", "fa", False),
        ("Compare totals and explain one difference.", "en", True),
        ("نتیجهٔ دو روش در SQL را با هم مقایسه کنید.", "fa", True),
        ("Compare two totals and check ۲ rows.", "fa", False),
        ("Data analysis", "en", False),
        (" ۱ . ", "en", False),
    ],
)
def test_avoid_restating_the_skill_or_replying_in_another_language(
    sentence: str, language: str, accepted: bool
) -> None:
    name = "تحلیل داده" if language == "fa" else "Data analysis"
    assert _matches_request(sentence, language, [name]) is accepted

