"""
Deterministic skill gap prioritization engine.

Calculates skill gaps between user's current assessment and target role requirements
using the formula:
priority = demand × (required - current) × prerequisite_boost

Complies with Constitution Principle I:
- Deterministic mathematical prioritization
- Human-readable rationale explanations
- Clear separation between essential and bonus skills
- Zero probabilistic claims
"""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID


@dataclass
class SkillRequirementInput:
    """Input representation of a role's skill requirement."""

    skill_id: UUID
    skill_name_fa: str
    skill_name_en: str
    importance: Literal["essential", "bonus"]
    required_level: int  # 1-4
    market_demand: float | None  # 0.0-1.0
    unblocks_skill_ids: list[UUID]  # Skills that depend on this one


@dataclass
class UserSkillInput:
    """Input representation of a user's current skill assessment."""

    skill_id: UUID
    level: int  # 0-4


@dataclass
class PrioritizedGap:
    """A prioritized skill gap with transparent calculation metrics."""

    skill_id: UUID
    skill_name_fa: str
    skill_name_en: str
    importance: Literal["essential", "bonus"]
    required_level: int
    current_level: int
    gap_size: int
    market_demand: float | None
    prerequisite_boost: float
    priority_score: float
    rationale_fa: str
    rationale_en: str
    estimated_hours: int


@dataclass
class GapAnalysisResult:
    """Complete results of gap analysis."""

    essential_gaps: list[PrioritizedGap]
    bonus_gaps: list[PrioritizedGap]
    covered_skills_count: int
    total_required_skills: int
    readiness_percentage: float


class GapCalculator:
    """
    Deterministic engine for computing and prioritizing career skill gaps.

    Features:
    - Pure mathematical priority calculation (zero randomness)
    - Prerequisite graph weighting
    - Transparent explanations for learning sequence
    """

    # Multiplier per unblocked downstream skill
    PREREQUISITE_BOOST_PER_CHILD = 0.2
    MAX_PREREQUISITE_BOOST = 2.0

    # Base hours per gap level (heuristic based on adult learning models)
    HOURS_PER_LEVEL = 20

    def calculate_gaps(
        self,
        requirements: list[SkillRequirementInput],
        user_skills: list[UserSkillInput],
    ) -> GapAnalysisResult:
        """
        Calculate and prioritize all skill gaps for a user against target requirements.

        Formula:
        priority_score = market_demand × (required_level - current_level) × prerequisite_boost
        """
        # Map user skills by skill_id for fast lookup
        user_skill_map: dict[UUID, int] = {
            us.skill_id: us.level for us in user_skills
        }

        essential_gaps: list[PrioritizedGap] = []
        bonus_gaps: list[PrioritizedGap] = []
        covered_count = 0

        for req in requirements:
            current_level = user_skill_map.get(req.skill_id, 0)

            # If user already meets or exceeds required level, it's covered
            if current_level >= req.required_level:
                covered_count += 1
                continue

            # Calculate gap size
            gap_size = req.required_level - current_level

            # Calculate prerequisite boost based on how many skills this unblocks
            prerequisite_boost = self._calculate_prerequisite_boost(req.unblocks_skill_ids)

            # Core deterministic formula
            # Until enough postings were read the demand is unknown, and it neither raises nor lowers a skill
            weight = 1.0 if req.market_demand is None else req.market_demand
            priority_score = weight * gap_size * prerequisite_boost
            # Round for consistent precision
            priority_score = round(priority_score, 4)

            # Estimated study hours based on gap size and complexity
            estimated_hours = gap_size * self.HOURS_PER_LEVEL

            # Generate transparent rationales
            rationale_fa = self._generate_rationale_fa(
                req.market_demand, gap_size, len(req.unblocks_skill_ids)
            )
            rationale_en = self._generate_rationale_en(
                req.market_demand, gap_size, len(req.unblocks_skill_ids)
            )

            gap_item = PrioritizedGap(
                skill_id=req.skill_id,
                skill_name_fa=req.skill_name_fa,
                skill_name_en=req.skill_name_en,
                importance=req.importance,
                required_level=req.required_level,
                current_level=current_level,
                gap_size=gap_size,
                market_demand=req.market_demand,
                prerequisite_boost=prerequisite_boost,
                priority_score=priority_score,
                rationale_fa=rationale_fa,
                rationale_en=rationale_en,
                estimated_hours=estimated_hours,
            )

            if req.importance == "essential":
                essential_gaps.append(gap_item)
            else:
                bonus_gaps.append(gap_item)

        # Sort strictly descending by priority score
        # Secondary sort by gap_size descending for deterministic tie-breaking
        essential_gaps.sort(
            key=lambda g: (g.priority_score, g.gap_size, str(g.skill_id)),
            reverse=True
        )
        bonus_gaps.sort(
            key=lambda g: (g.priority_score, g.gap_size, str(g.skill_id)),
            reverse=True
        )

        total_reqs = len(requirements)
        readiness_percentage = (
            (covered_count / total_reqs * 100.0) if total_reqs > 0 else 0.0
        )
        readiness_percentage = round(readiness_percentage, 1)

        return GapAnalysisResult(
            essential_gaps=essential_gaps,
            bonus_gaps=bonus_gaps,
            covered_skills_count=covered_count,
            total_required_skills=total_reqs,
            readiness_percentage=readiness_percentage,
        )

    def _calculate_prerequisite_boost(self, unblocks_skill_ids: list[UUID]) -> float:
        """
        Calculate priority multiplier based on prerequisite dependencies.

        Skills that unblock many other skills get prioritized earlier in the roadmap.
        Base boost is 1.0 (no dependencies).
        """
        child_count = len(unblocks_skill_ids)
        if child_count == 0:
            return 1.0

        boost = 1.0 + (child_count * self.PREREQUISITE_BOOST_PER_CHILD)
        return min(boost, self.MAX_PREREQUISITE_BOOST)

    def _generate_rationale_fa(
        self, demand: float | None, gap_size: int, unblocks_count: int
    ) -> str:
        """Generate Persian explanation for why this gap has its priority ranking."""
        demand_text = "هنوز آمار نداریم" if demand is None else f"{int(demand * 100)}٪"
        reasons = [f"چند درصد آگهی‌ها: {demand_text}", f"{gap_size} سطح کم دارید"]

        if unblocks_count > 0:
            reasons.append(f"پیش‌نیاز {unblocks_count} مهارت دیگر")

        return " | ".join(reasons)

    def _generate_rationale_en(
        self, demand: float | None, gap_size: int, unblocks_count: int
    ) -> str:
        """Generate English explanation for why this gap has its priority ranking."""
        demand_text = "not enough data" if demand is None else f"{int(demand * 100)}%"
        reasons = [f"Market demand: {demand_text}", f"Skill gap: {gap_size} levels"]

        if unblocks_count > 0:
            reasons.append(f"Prerequisite for {unblocks_count} other skills")

        return " | ".join(reasons)
