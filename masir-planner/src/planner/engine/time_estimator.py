"""
Range-based completion time estimator with 104-week ceiling validation.

Calculates min-max week ranges based on user capacity, respects the constitutional
104-week ceiling, and accounts for holidays, busy periods, and prerequisites.
"""

import math
from dataclasses import dataclass, field
from typing import Any


class PlanInfeasibleError(Exception):
    """Raised when a learning plan exceeds the 104-week constitutional ceiling."""

    def __init__(self, total_hours: int, available_hours: int, ceiling_weeks: int = 104):
        self.total_hours = total_hours
        self.available_hours = available_hours
        self.ceiling_weeks = ceiling_weeks
        super().__init__(
            f"Learning plan is infeasible: requires {total_hours} hours which exceeds maximum "
            f"available {available_hours} hours within the {ceiling_weeks} weeks ({ceiling_weeks}-week constitutional ceiling). "
            f"Please reduce scope or increase weekly hours."
        )


@dataclass
class WeeklyCapacity:
    """User weekly study capacity configuration."""
    weekly_hours: int  # 2 to 40 hours
    efficiency_factor: float = 1.0  # 0.7 (slower) to 1.3 (faster)
    availability_weeks: int = 50  # Weeks available per year (accounting for holidays)


@dataclass
class TimeEstimate:
    """Range-based time estimate for roadmap completion."""
    weeks_min: int
    weeks_max: int
    total_hours_min: int
    total_hours_max: int
    status: str  # "feasible", "warning", "infeasible"
    recommended_weekly_hours: int
    critical_path_weeks: int
    buffer_percentage: float = 20.0  # 20% buffer for real-world delays


@dataclass
class ScheduledItem:
    """Item scheduled within a learning timeline."""
    skill_id: str
    priority_score: float
    start_week: int
    duration_weeks: int
    hours: int


@dataclass
class LearningSchedule:
    """Complete scheduled learning plan."""
    items: list[ScheduledItem] = field(default_factory=list)
    total_weeks: int = 0
    weekly_hours_distribution: dict[int, int] = field(default_factory=dict)


class TimeEstimator:
    """
    Calculates range-based completion time estimates for learning roadmaps.

    Enforces Constitution Principle I:
    - Never promises single-point completion dates
    - Always provides realistic min-max ranges
    - Enforces 104-week maximum ceiling
    """

    MAX_PLAN_WEEKS = 104  # 2-year constitutional ceiling
    MIN_WEEKLY_HOURS = 2
    MAX_WEEKLY_HOURS = 40
    DEFAULT_BUFFER_PERCENTAGE = 0.25  # 25% buffer for practice and review

    def __init__(self) -> None:
        """Initialize the time estimator."""
        pass

    async def estimate_completion_time(
        self,
        skill_gaps: list[Any],
        user_capacity: Any,
        include_buffer: bool = True
    ) -> TimeEstimate:
        """
        Estimate completion time range for a set of skill gaps.

        Args:
            skill_gaps: List of skill gap objects with estimated_hours
            user_capacity: User capacity constraints (weekly_hours, etc.)
            include_buffer: Whether to include realistic buffer time

        Returns:
            TimeEstimate with min and max week ranges

        Raises:
            PlanInfeasibleError: If estimated time exceeds 104 weeks
        """
        if not skill_gaps:
            return TimeEstimate(
                weeks_min=1,
                weeks_max=2,
                total_hours_min=0,
                total_hours_max=0,
                status="feasible",
                recommended_weekly_hours=getattr(user_capacity, 'weekly_hours', 10),
                critical_path_weeks=1
            )

        # Calculate base hours needed
        base_hours = sum(getattr(gap, 'estimated_hours', 40) for gap in skill_gaps)

        # Apply buffer factor (learning takes longer than pure content consumption)
        buffer_factor = (1.0 + self.DEFAULT_BUFFER_PERCENTAGE) if include_buffer else 1.0

        # Calculate effective weekly hours based on user capacity and efficiency
        effective_weekly = self._calculate_effective_weekly_hours(user_capacity)

        # Calculate range: min assumes high focus/efficiency, max accounts for hurdles
        hours_min = int(base_hours * 0.9)  # 10% faster if concepts click
        hours_max = int(base_hours * buffer_factor * 1.2)  # 20% slower with practice/projects

        # Calculate weeks based on capacity
        weeks_min = max(2, math.ceil(hours_min / (effective_weekly * 1.2)))
        weeks_max = max(weeks_min + 2, math.ceil(hours_max / (effective_weekly * 0.8)))

        # Factor in dependencies and sequential learning requirements
        dependency_duration = self._estimate_duration_with_dependencies(skill_gaps)
        weeks_min = max(weeks_min, math.ceil(dependency_duration * 0.8))
        if include_buffer:
            weeks_max = max(weeks_max, math.ceil(dependency_duration * 1.2) + 2)
        else:
            weeks_max = max(weeks_max, math.ceil(dependency_duration * 1.0))

        # Check constitutional ceiling
        if weeks_max > self.MAX_PLAN_WEEKS:
            available_hours = effective_weekly * self.MAX_PLAN_WEEKS
            raise PlanInfeasibleError(
                total_hours=hours_max,
                available_hours=int(available_hours),
                ceiling_weeks=self.MAX_PLAN_WEEKS
            )

        # Determine status
        status = "feasible"
        if weeks_max > 78:  # 1.5 years - warning threshold
            status = "warning"

        return TimeEstimate(
            weeks_min=weeks_min,
            weeks_max=weeks_max,
            total_hours_min=hours_min,
            total_hours_max=hours_max,
            status=status,
            recommended_weekly_hours=getattr(user_capacity, 'weekly_hours', 10),
            critical_path_weeks=dependency_duration
        )

    def _calculate_effective_weekly_hours(self, capacity: Any) -> float:
        """Calculate effective weekly study hours accounting for efficiency factor."""
        weekly_hours = getattr(capacity, 'weekly_hours', 10)
        efficiency = getattr(capacity, 'efficiency_factor', 1.0)

        # Clamp weekly hours to allowed range
        clamped_hours = max(self.MIN_WEEKLY_HOURS, min(weekly_hours, self.MAX_WEEKLY_HOURS))

        # Apply efficiency factor with reasonable limits
        effective = clamped_hours * max(0.5, min(efficiency, 1.5))
        return max(1.0, effective)

    def _estimate_duration_with_dependencies(self, gaps: list[Any]) -> int:
        """Estimate minimum weeks accounting for sequential prerequisite dependencies."""
        if not gaps:
            return 0

        # Group by prerequisite level/depth
        levels: dict[int, list[int]] = {}
        for gap in gaps:
            level = getattr(gap, 'prerequisite_level', 0)
            hours = getattr(gap, 'estimated_hours', 40)
            if level not in levels:
                levels[level] = []
            levels[level].append(hours)

        # Sequential levels must be completed in order.
        # Within the same level, skills can be studied concurrently with minor concurrency overhead.
        total_sequential_weeks = 0
        for hours_list in levels.values():
            max_h = max(hours_list)
            other_h = sum(hours_list) - max_h
            level_weeks = math.ceil(max_h / 10) + math.ceil(other_h * 0.2 / 10)
            total_sequential_weeks += level_weeks

        return max(1, total_sequential_weeks)

    async def create_learning_schedule(
        self,
        skill_gaps: list[Any],
        user_capacity: Any
    ) -> LearningSchedule:
        """
        Create a detailed week-by-week learning schedule.

        Args:
            skill_gaps: List of prioritized skill gaps
            user_capacity: User weekly study constraints

        Returns:
            LearningSchedule with scheduled items
        """
        schedule = LearningSchedule()
        effective_hours = self._calculate_effective_weekly_hours(user_capacity)

        current_week = 1

        for gap in skill_gaps:
            gap_hours = getattr(gap, 'estimated_hours', 40)
            priority = getattr(gap, 'priority_score', 0.5)
            skill_id = getattr(gap, 'skill_id', str(gap))

            # Calculate duration in weeks
            duration_weeks = max(1, math.ceil(gap_hours / effective_hours))

            schedule.items.append(ScheduledItem(
                skill_id=str(skill_id),
                priority_score=priority,
                start_week=current_week,
                duration_weeks=duration_weeks,
                hours=gap_hours
            ))

            current_week += duration_weeks

        schedule.total_weeks = current_week - 1
        return schedule
