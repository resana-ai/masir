"""
Hypothesis property-based tests for deterministic skill gap prioritization.

Tests the mathematical formula and ordering constraints per spec:
priority = demand × (required - current) × prerequisite_boost

Properties verified:
1. Determinism: Same inputs always produce identical priority rankings
2. Monotonicity: Higher demand increases priority (all else equal)
3. Monotonicity: Larger gap increases priority (all else equal)
4. Monotonicity: Higher prerequisite boost increases priority (all else equal)
5. Prerequisite ordering: Skills that unblock others have higher priority
6. Zero gap = Zero priority (skills already mastered have no gap)
"""

from uuid import uuid4

from hypothesis import given, settings
from hypothesis import strategies as st

from planner.engine.gap_calculator import (
    GapCalculator,
    SkillRequirementInput,
    UserSkillInput,
)


# Hypothesis strategies for generating test data
@st.composite
def skill_requirement_strategy(draw):
    """Generate valid skill requirements."""
    return SkillRequirementInput(
        skill_id=uuid4(),
        skill_name_fa=draw(st.text(min_size=2, max_size=50)),
        skill_name_en=draw(st.text(min_size=2, max_size=50)),
        importance=draw(st.sampled_from(["essential", "bonus"])),
        required_level=draw(st.integers(min_value=1, max_value=4)),
        market_demand=draw(st.floats(min_value=0.0, max_value=1.0)),
        unblocks_skill_ids=draw(st.lists(st.uuids(), max_size=3)),
    )


@st.composite
def user_skill_strategy(draw):
    """Generate valid user skills."""
    return UserSkillInput(
        skill_id=draw(st.uuids()),
        level=draw(st.integers(min_value=0, max_value=4)),
    )


class TestDeterministicGapPriorityProperties:
    """Property-based tests for gap prioritization formula."""

    @given(
        requirements=st.lists(skill_requirement_strategy(), min_size=1, max_size=10),
        user_skills=st.lists(user_skill_strategy(), max_size=10)
    )
    @settings(max_examples=50)
    def test_determinism_property(
        self, requirements: list[SkillRequirementInput], user_skills: list[UserSkillInput]
    ):
        """Property: Identical inputs must ALWAYS produce identical results."""
        calculator = GapCalculator()

        # Run prioritization twice with identical inputs
        result1 = calculator.calculate_gaps(requirements, user_skills)
        result2 = calculator.calculate_gaps(requirements, user_skills)

        # Must have identical length
        assert len(result1.essential_gaps) == len(result2.essential_gaps)
        assert len(result1.bonus_gaps) == len(result2.bonus_gaps)

        # Must have identical ordering and scores
        for gap1, gap2 in zip(result1.essential_gaps, result2.essential_gaps, strict=True):
            assert gap1.skill_id == gap2.skill_id
            assert gap1.priority_score == gap2.priority_score
            assert gap1.gap_size == gap2.gap_size

        for gap1, gap2 in zip(result1.bonus_gaps, result2.bonus_gaps, strict=True):
            assert gap1.skill_id == gap2.skill_id
            assert gap1.priority_score == gap2.priority_score
            assert gap1.gap_size == gap2.gap_size

    @given(
        base_demand=st.floats(min_value=0.1, max_value=0.8),
        demand_increase=st.floats(min_value=0.05, max_value=0.19),
        required_level=st.integers(min_value=2, max_value=4),
        current_level=st.integers(min_value=0, max_value=1),
    )
    @settings(max_examples=30)
    def test_demand_monotonicity_property(
        self, base_demand: float, demand_increase: float, required_level: int, current_level: int
    ):
        """Property: Higher market demand must increase or preserve priority score."""
        calculator = GapCalculator()
        skill_id = uuid4()

        low_demand_req = [
            SkillRequirementInput(
                skill_id=skill_id,
                skill_name_fa="مهارت",
                skill_name_en="Skill",
                importance="essential",
                required_level=required_level,
                market_demand=base_demand,
                unblocks_skill_ids=[],
            )
        ]

        high_demand_req = [
            SkillRequirementInput(
                skill_id=skill_id,
                skill_name_fa="مهارت",
                skill_name_en="Skill",
                importance="essential",
                required_level=required_level,
                market_demand=base_demand + demand_increase,
                unblocks_skill_ids=[],
            )
        ]

        user_skills = [UserSkillInput(skill_id=skill_id, level=current_level)]

        low_result = calculator.calculate_gaps(low_demand_req, user_skills)
        high_result = calculator.calculate_gaps(high_demand_req, user_skills)

        assert len(low_result.essential_gaps) == 1
        assert len(high_result.essential_gaps) == 1

        # Higher demand must result in higher priority score
        assert high_result.essential_gaps[0].priority_score > low_result.essential_gaps[0].priority_score

    @given(
        demand=st.floats(min_value=0.1, max_value=1.0),
        low_gap_current=st.integers(min_value=2, max_value=3),
        high_gap_current=st.integers(min_value=0, max_value=1),
        required_level=st.just(4),
    )
    @settings(max_examples=30)
    def test_gap_size_monotonicity_property(
        self, demand: float, low_gap_current: int, high_gap_current: int, required_level: int
    ):
        """Property: Larger gap (required - current) must increase priority score."""
        calculator = GapCalculator()
        skill_id = uuid4()

        requirements = [
            SkillRequirementInput(
                skill_id=skill_id,
                skill_name_fa="مهارت",
                skill_name_en="Skill",
                importance="essential",
                required_level=required_level,
                market_demand=demand,
                unblocks_skill_ids=[],
            )
        ]

        # Small gap test
        small_gap_user = [UserSkillInput(skill_id=skill_id, level=low_gap_current)]
        small_gap_result = calculator.calculate_gaps(requirements, small_gap_user)

        # Large gap test
        large_gap_user = [UserSkillInput(skill_id=skill_id, level=high_gap_current)]
        large_gap_result = calculator.calculate_gaps(requirements, large_gap_user)

        assert len(small_gap_result.essential_gaps) == 1
        assert len(large_gap_result.essential_gaps) == 1

        # Larger gap must yield higher priority score
        assert large_gap_result.essential_gaps[0].priority_score > small_gap_result.essential_gaps[0].priority_score

    @given(
        demand=st.floats(min_value=0.1, max_value=1.0),
        required_level=st.integers(min_value=1, max_value=4),
        current_level=st.integers(min_value=0, max_value=3),
        unblocked_count=st.integers(min_value=1, max_value=3),
    )
    @settings(max_examples=30)
    def test_prerequisite_boost_property(
        self, demand: float, required_level: int, current_level: int, unblocked_count: int
    ):
        """Property: Skills that unblock others must have prerequisite boost >= 1.0."""
        # Ensure there is actually a gap
        if current_level >= required_level:
            current_level = max(0, required_level - 1)

        calculator = GapCalculator()
        skill_id = uuid4()
        unblocked_ids = [uuid4() for _ in range(unblocked_count)]

        no_unblock_req = [
            SkillRequirementInput(
                skill_id=skill_id,
                skill_name_fa="مهارت",
                skill_name_en="Skill",
                importance="essential",
                required_level=required_level,
                market_demand=demand,
                unblocks_skill_ids=[],  # Unblocks nothing
            )
        ]

        unblocking_req = [
            SkillRequirementInput(
                skill_id=skill_id,
                skill_name_fa="مهارت",
                skill_name_en="Skill",
                importance="essential",
                required_level=required_level,
                market_demand=demand,
                unblocks_skill_ids=unblocked_ids,  # Unblocks other skills
            )
        ]

        user_skills = [UserSkillInput(skill_id=skill_id, level=current_level)]

        no_boost_result = calculator.calculate_gaps(no_unblock_req, user_skills)
        boosted_result = calculator.calculate_gaps(unblocking_req, user_skills)

        assert len(no_boost_result.essential_gaps) == 1
        assert len(boosted_result.essential_gaps) == 1

        # Unblocking skill must have higher or equal priority score
        assert boosted_result.essential_gaps[0].priority_score >= no_boost_result.essential_gaps[0].priority_score
        assert boosted_result.essential_gaps[0].prerequisite_boost >= 1.0

    @given(
        demand=st.floats(min_value=0.0, max_value=1.0),
        level=st.integers(min_value=1, max_value=4),
    )
    @settings(max_examples=20)
    def test_zero_gap_elimination_property(self, demand: float, level: int):
        """Property: If user already meets or exceeds required level, no gap is returned."""
        calculator = GapCalculator()
        skill_id = uuid4()

        requirements = [
            SkillRequirementInput(
                skill_id=skill_id,
                skill_name_fa="مهارت",
                skill_name_en="Skill",
                importance="essential",
                required_level=level,
                market_demand=demand,
                unblocks_skill_ids=[],
            )
        ]

        # User meets required level exactly
        user_skills_exact = [UserSkillInput(skill_id=skill_id, level=level)]
        result_exact = calculator.calculate_gaps(requirements, user_skills_exact)
        assert len(result_exact.essential_gaps) == 0

        # User exceeds required level (if level < 4)
        if level < 4:
            user_skills_exceed = [UserSkillInput(skill_id=skill_id, level=level + 1)]
            result_exceed = calculator.calculate_gaps(requirements, user_skills_exceed)
            assert len(result_exceed.essential_gaps) == 0

    @given(
        requirements=st.lists(skill_requirement_strategy(), min_size=2, max_size=10),
    )
    @settings(max_examples=30)
    def test_priority_sorting_property(self, requirements: list[SkillRequirementInput]):
        """Property: Gaps must be strictly sorted by priority score in descending order."""
        calculator = GapCalculator()
        user_skills = []  # User has no skills, all requirements are gaps

        result = calculator.calculate_gaps(requirements, user_skills)

        # Essential gaps must be sorted descending
        for i in range(len(result.essential_gaps) - 1):
            assert (
                result.essential_gaps[i].priority_score >= result.essential_gaps[i + 1].priority_score
            )

        # Bonus gaps must be sorted descending
        for i in range(len(result.bonus_gaps) - 1):
            assert (
                result.bonus_gaps[i].priority_score >= result.bonus_gaps[i + 1].priority_score
            )
