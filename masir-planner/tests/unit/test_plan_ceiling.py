"""
Unit tests for execution ceiling validation ensuring plans never exceed 104 weeks.

Tests the Constitutional Principle I constraint that no learning plan can promise
completion beyond 104 weeks (2 years), returning 'plan-infeasible' status instead.
"""

from dataclasses import dataclass

import pytest

from planner.engine.time_estimator import PlanInfeasibleError, TimeEstimator


@dataclass
class MockSkillGap:
    """Mock skill gap for testing time estimation."""
    skill_id: str
    estimated_hours: int
    priority_score: float
    prerequisite_level: int = 0


@dataclass
class MockUserCapacity:
    """Mock user capacity constraints."""
    weekly_hours: int
    efficiency_factor: float = 1.0  # 0.5 to 1.5 based on experience
    availability_weeks: int = 52  # Weeks available per year


class TestPlanCeiling:
    """Test 104-week execution ceiling validation."""

    @pytest.fixture
    def time_estimator(self):
        """Create time estimator for testing."""
        return TimeEstimator()

    @pytest.fixture
    def low_capacity_user(self):
        """User with minimal weekly capacity."""
        return MockUserCapacity(
            weekly_hours=2,  # Minimum allowed
            efficiency_factor=0.7,  # Below average efficiency
            availability_weeks=45   # Some weeks unavailable
        )

    @pytest.fixture
    def high_capacity_user(self):
        """User with maximum weekly capacity."""
        return MockUserCapacity(
            weekly_hours=40,  # Maximum allowed
            efficiency_factor=1.3,  # Above average efficiency
            availability_weeks=50   # Most weeks available
        )

    @pytest.fixture
    def massive_skill_gaps(self):
        """Unrealistically large skill gap list."""
        return [
            MockSkillGap(f"skill_{i}", estimated_hours=120, priority_score=0.8)
            for i in range(50)  # 50 skills × 120 hours = 6000 total hours
        ]

    @pytest.fixture
    def reasonable_skill_gaps(self):
        """Reasonable skill gap list that should fit in 104 weeks."""
        return [
            MockSkillGap(f"skill_{i}", estimated_hours=40, priority_score=0.9 - i*0.1)
            for i in range(8)  # 8 skills × 40 hours = 320 total hours
        ]

    def test_constitutional_ceiling_constant(self, time_estimator):
        """Verify 104-week ceiling is properly defined as constant."""
        assert time_estimator.MAX_PLAN_WEEKS == 104
        assert time_estimator.MAX_PLAN_WEEKS == 2 * 52  # 2 years

    @pytest.mark.asyncio
    async def test_plan_infeasible_when_exceeding_ceiling(
        self, time_estimator, low_capacity_user, massive_skill_gaps
    ):
        """Verify plans exceeding 104 weeks return plan-infeasible status."""
        # Low capacity + massive gaps should exceed 104 weeks
        with pytest.raises(PlanInfeasibleError) as exc_info:
            await time_estimator.estimate_completion_time(
                skill_gaps=massive_skill_gaps,
                user_capacity=low_capacity_user
            )

        assert "exceeds maximum" in str(exc_info.value).lower()
        assert "104 weeks" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_feasible_plan_within_ceiling(
        self, time_estimator, high_capacity_user, reasonable_skill_gaps
    ):
        """Verify reasonable plans stay within 104-week ceiling."""
        estimate = await time_estimator.estimate_completion_time(
            skill_gaps=reasonable_skill_gaps,
            user_capacity=high_capacity_user
        )

        assert estimate.weeks_min <= 104
        assert estimate.weeks_max <= 104
        assert estimate.status == "feasible"

    @pytest.mark.asyncio
    async def test_range_estimates_never_single_point(
        self, time_estimator, high_capacity_user, reasonable_skill_gaps
    ):
        """Verify estimates always provide ranges, never single points."""
        estimate = await time_estimator.estimate_completion_time(
            skill_gaps=reasonable_skill_gaps,
            user_capacity=high_capacity_user
        )

        # Constitution Principle I: No single-point guarantees
        assert estimate.weeks_min < estimate.weeks_max
        assert estimate.weeks_max - estimate.weeks_min >= 2  # Meaningful range

    def test_capacity_calculation_edge_cases(self, time_estimator):
        """Test weekly capacity calculations with edge cases."""
        # Minimum capacity user
        min_user = MockUserCapacity(weekly_hours=2, efficiency_factor=0.5)
        effective_min = time_estimator._calculate_effective_weekly_hours(min_user)
        assert effective_min >= 1.0  # Should have some minimum floor

        # Maximum capacity user
        max_user = MockUserCapacity(weekly_hours=40, efficiency_factor=1.5)
        effective_max = time_estimator._calculate_effective_weekly_hours(max_user)
        assert effective_max <= 60  # Should have reasonable ceiling

    @pytest.mark.asyncio
    async def test_progressive_skill_scheduling(
        self, time_estimator, high_capacity_user, reasonable_skill_gaps
    ):
        """Verify skills are scheduled progressively, respecting prerequisites."""
        # Sort gaps by priority (higher priority first)
        sorted_gaps = sorted(reasonable_skill_gaps, key=lambda g: g.priority_score, reverse=True)

        schedule = await time_estimator.create_learning_schedule(
            skill_gaps=sorted_gaps,
            user_capacity=high_capacity_user
        )

        # Verify schedule respects priority order
        scheduled_priorities = [item.priority_score for item in schedule.items]
        assert scheduled_priorities == sorted(scheduled_priorities, reverse=True)

        # Verify total duration doesn't exceed ceiling
        assert schedule.total_weeks <= 104

    @pytest.mark.asyncio
    async def test_holiday_and_busy_period_adjustment(self, time_estimator):
        """Verify time estimates account for holidays and busy periods."""
        user_with_holidays = MockUserCapacity(
            weekly_hours=20,
            availability_weeks=40  # 12 weeks unavailable due to holidays/busy periods
        )

        moderate_gaps = [
            MockSkillGap(f"skill_{i}", estimated_hours=60, priority_score=0.8)
            for i in range(6)
        ]

        estimate = await time_estimator.estimate_completion_time(
            skill_gaps=moderate_gaps,
            user_capacity=user_with_holidays
        )

        # Should account for reduced availability
        # 6 skills × 60 hours = 360 hours
        # 20 hours/week × 40 available weeks = 800 available hours
        # Should be feasible but account for gaps
        assert estimate.status == "feasible"
        assert estimate.weeks_max > estimate.weeks_min

    def test_infeasible_plan_response_structure(self, time_estimator):
        """Verify infeasible plan error contains required information."""
        try:
            # Manually trigger infeasible scenario
            raise PlanInfeasibleError(
                total_hours=8000,
                available_hours=2080,  # 40 hours/week × 52 weeks
                ceiling_weeks=104
            )
        except PlanInfeasibleError as e:
            assert e.total_hours == 8000
            assert e.available_hours == 2080
            assert e.ceiling_weeks == 104
            assert "reduce scope" in str(e).lower() or "infeasible" in str(e).lower()

    @pytest.mark.asyncio
    async def test_buffer_time_inclusion(
        self, time_estimator, high_capacity_user, reasonable_skill_gaps
    ):
        """Verify estimates include realistic buffer time for learning challenges."""
        estimate_no_buffer = await time_estimator.estimate_completion_time(
            skill_gaps=reasonable_skill_gaps,
            user_capacity=high_capacity_user,
            include_buffer=False
        )

        estimate_with_buffer = await time_estimator.estimate_completion_time(
            skill_gaps=reasonable_skill_gaps,
            user_capacity=high_capacity_user,
            include_buffer=True
        )

        # Buffer should increase time estimates
        assert estimate_with_buffer.weeks_min >= estimate_no_buffer.weeks_min
        assert estimate_with_buffer.weeks_max > estimate_no_buffer.weeks_max

    def test_prerequisite_dependency_impact(self, time_estimator):
        """Verify prerequisite dependencies extend timeline appropriately."""
        # Sequential dependencies should increase total time
        sequential_gaps = [
            MockSkillGap("fundamental", 80, 1.0, prerequisite_level=0),
            MockSkillGap("intermediate", 100, 0.9, prerequisite_level=1),
            MockSkillGap("advanced", 120, 0.8, prerequisite_level=2)
        ]

        # Parallel skills should have less time impact
        parallel_gaps = [
            MockSkillGap("skill_a", 100, 1.0, prerequisite_level=0),
            MockSkillGap("skill_b", 100, 0.9, prerequisite_level=0),
            MockSkillGap("skill_c", 100, 0.8, prerequisite_level=0)
        ]

        sequential_duration = time_estimator._estimate_duration_with_dependencies(
            sequential_gaps
        )
        parallel_duration = time_estimator._estimate_duration_with_dependencies(
            parallel_gaps
        )

        # Sequential should take longer due to dependencies
        assert sequential_duration > parallel_duration
