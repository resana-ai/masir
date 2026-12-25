"""The builder's optional writer: it can word a milestone, and nothing else."""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from planner.engine.roadmap_builder import RoadmapBuilder, SynthesizedRoadmap
from planner.engine.time_estimator import WeeklyCapacity


class Writer:
    def __init__(self, answer: dict[str, str] | None) -> None:
        self.answer = answer
        self.asked: list[dict[str, object]] = []

    async def synthesize_milestone(self, **asked: object) -> dict[str, str] | None:
        self.asked.append(asked)
        return self.answer


async def build(writer: Writer | None, skills: int = 1, mode: str = "full") -> SynthesizedRoadmap:
    gaps = [
        SimpleNamespace(
            id=uuid4(),
            name="Python",
            skill_name_fa="پایتون",
            skill_name_en="Python",
            current_level=0,
            required_level=2,
            gap_size=2,
            estimated_hours=30,
            prerequisites=[],
        )
        for _ in range(skills)
    ]
    return await RoadmapBuilder(ai_client=writer).build_roadmap(
        goal_id=uuid4(),
        role_title_fa="توسعه‌دهنده فرانت‌اند",
        role_title_en="Frontend Developer",
        skill_gaps=gaps,
        user_capacity=WeeklyCapacity(weekly_hours=10),
        generation_mode=mode,
    )


async def test_the_writer_words_the_milestone() -> None:
    writer = Writer({"title": "گام ۱", "description": "شرح"})
    [milestone] = (await build(writer)).milestones
    assert (milestone.title, milestone.description) == ("گام ۱", "شرح")
    assert writer.asked[0]["skill_names_en"] == ["Python"]


async def test_fallback_when_the_writer_has_no_answer() -> None:
    [written] = (await build(Writer(None))).milestones
    [plain] = (await build(None)).milestones
    assert (written.title, written.description) == (plain.title, plain.description)
    assert "پایتون" in written.title + written.description


async def test_simple_mode_never_asks_the_writer() -> None:
    writer = Writer({"title": "x", "description": "y"})
    await build(writer, mode="simple")
    assert writer.asked == []


@pytest.mark.parametrize("writer", [None, Writer(None)])
async def test_roadmap_builder_without_skills(writer: Writer | None) -> None:
    roadmap = await build(writer, skills=0)
    assert len(roadmap.milestones) == 0
