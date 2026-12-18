"""
Market demand aggregation with statistical sample size validation.

Implements the <30 postings threshold rule per Constitution Principle I:
"Market demand percentages are never shown for roles with fewer than 30 postings
in the observation window."
"""

from collections import Counter
from dataclasses import dataclass
from datetime import date

from planner.models.posting import JobPosting


@dataclass
class ObservationWindow:
    """Date range for market observations."""
    start_date: date
    end_date: date


@dataclass
class SkillDemand:
    """Demand statistics for a specific skill."""
    skill_name: str
    demand_percentage: float
    sample_size: int
    total_postings: int


@dataclass
class MarketSummary:
    """High-level market summary statistics."""
    total_postings: int
    cities: list[str]
    remote_percentage: float
    insufficient_data: bool


@dataclass
class MarketSnapshot:
    """Complete market demand snapshot for a role."""
    role_id: str
    sample_size: int
    insufficient_data: bool
    observation_window: ObservationWindow
    skill_demands: list[SkillDemand] | None
    market_summary: MarketSummary
    minimum_sample_threshold: int = 30
    data_quality_note: str | None = None


class MarketAggregator:
    """
    Aggregates job postings into market demand snapshots with statistical validation.

    Enforces the 30-posting minimum sample size threshold for statistical reliability.
    """

    MINIMUM_SAMPLE_SIZE = 30

    def aggregate_market_demand(
        self,
        role_id: str,
        postings: list[JobPosting],
        observation_window: tuple[date, date]
    ) -> MarketSnapshot:
        """
        Aggregate job postings into market demand snapshot.

        Args:
            role_id: Target role identifier
            postings: List of job postings in observation window
            observation_window: (start_date, end_date) tuple

        Returns:
            MarketSnapshot with demand data or insufficient_data flag
        """
        sample_size = len(postings)
        insufficient_data = sample_size < self.MINIMUM_SAMPLE_SIZE

        window = ObservationWindow(
            start_date=observation_window[0],
            end_date=observation_window[1]
        )

        # Calculate market summary (basic stats always available)
        market_summary = self._calculate_market_summary(postings, insufficient_data)

        # Only calculate skill demands if we have sufficient data
        skill_demands = None
        data_quality_note = None

        if not insufficient_data:
            skill_demands = self._calculate_skill_demands(postings)
        else:
            data_quality_note = "Sample size below statistical threshold"

        return MarketSnapshot(
            role_id=role_id,
            sample_size=sample_size,
            insufficient_data=insufficient_data,
            observation_window=window,
            skill_demands=skill_demands,
            market_summary=market_summary,
            minimum_sample_threshold=self.MINIMUM_SAMPLE_SIZE,
            data_quality_note=data_quality_note
        )

    def _calculate_market_summary(self, postings: list[JobPosting], insufficient_data: bool) -> MarketSummary:
        """Calculate basic market statistics."""
        total_postings = len(postings)

        if total_postings == 0:
            return MarketSummary(
                total_postings=0,
                cities=[],
                remote_percentage=0.0,
                insufficient_data=True
            )

        # Extract unique cities
        cities = sorted({posting.location for posting in postings})

        # Calculate remote percentage
        remote_count = sum(1 for posting in postings if posting.remote)
        remote_percentage = (remote_count / total_postings) * 100.0

        return MarketSummary(
            total_postings=total_postings,
            cities=sorted(cities),
            remote_percentage=remote_percentage,
            insufficient_data=insufficient_data
        )

    def _calculate_skill_demands(self, postings: list[JobPosting]) -> list[SkillDemand]:
        """Calculate skill demand percentages from postings."""
        if not postings:
            return []

        total_postings = len(postings)

        # Count skill occurrences across all postings
        skill_counts: Counter[str] = Counter()
        for posting in postings:
            for skill in posting.skills:
                skill_counts[skill.lower().strip()] += 1

        # Convert to demand percentages
        skill_demands = []
        for skill_name, count in skill_counts.most_common():
            demand_percentage = (count / total_postings) * 100.0
            skill_demands.append(SkillDemand(
                skill_name=skill_name,
                demand_percentage=demand_percentage,
                sample_size=count,
                total_postings=total_postings
            ))

        return skill_demands
