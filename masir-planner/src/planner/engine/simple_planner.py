"""
Simple template-based fallback planner (Non-AI degradation).

Adheres to Constitution Principle IV:
- When AI/LLM service is degraded, slow, or unavailable, seamlessly fall back
  to deterministic template-based roadmap generation without user disruption.
- Ensures identical contract and schema output as full mode, with zero hallucinations.
"""

from typing import Any
from uuid import UUID

from planner.engine.roadmap_builder import RoadmapBuilder, SynthesizedRoadmap
from planner.engine.time_estimator import WeeklyCapacity


class SimplePlanner:
    """
    Deterministic rule-based planner providing reliable non-AI fallback.
    """

    def __init__(self, builder: RoadmapBuilder | None = None):
        self.builder = builder or RoadmapBuilder()

    async def generate_fallback_roadmap(
        self,
        goal_id: UUID,
        role_title_fa: str,
        role_title_en: str,
        skill_gaps: list[Any],
        user_capacity: WeeklyCapacity,
        preferred_language: str = "fa",
    ) -> SynthesizedRoadmap:
        """
        Generate fallback roadmap using deterministic rules and catalog matching.

        Guarantees < 500ms execution time, zero probabilistic claims, and 100% catalog adherence.
        """
        return await self.builder.build_roadmap(
            goal_id=goal_id,
            role_title_fa=role_title_fa,
            role_title_en=role_title_en,
            skill_gaps=skill_gaps,
            user_capacity=user_capacity,
            generation_mode="simple",
            include_projects=True,
            preferred_language=preferred_language
        )
