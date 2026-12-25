"""
Unit tests for market demand aggregation with statistical sample size validation.

Tests the <30 postings threshold rule per Constitution Principle I:
"Market demand percentages are never shown for roles with fewer than 30 postings
in the observation window."
"""

from datetime import date

import pytest

from planner.aggregation.market_aggregation import MarketAggregator
from planner.models.posting import JobPosting


@pytest.fixture
def sample_postings() -> list[JobPosting]:
    """Generate sample job postings for testing."""
    postings = []
    for i in range(50):
        posting = JobPosting(
            id=f"posting_{i:03d}",
            title=f"Data Scientist {i}",
            company="Tech Corp",
            posted_date=date.today(),
            skills=["python", "sql", "machine-learning"] if i % 2 == 0 else ["r", "statistics"],
            location="Tehran",
            remote=i % 5 == 0,
            source="resana"
        )
        postings.append(posting)
    return postings


@pytest.fixture
def insufficient_postings() -> list[JobPosting]:
    """Generate insufficient sample (< 30) for testing threshold logic."""
    postings = []
    for i in range(25):  # Only 25 postings - below 30 threshold
        posting = JobPosting(
            id=f"small_posting_{i:03d}",
            title=f"Junior Developer {i}",
            company="Small Startup",
            posted_date=date.today(),
            skills=["javascript", "react"],
            location="Isfahan",
            remote=False,
            source="resana"
        )
        postings.append(posting)
    return postings


def test_sufficient_sample_shows_demand_percentage(sample_postings):
    """Verify that samples >= 30 postings show demand percentages."""
    aggregator = MarketAggregator()

    snapshot = aggregator.aggregate_market_demand(
        role_id="role_001",
        postings=sample_postings,
        observation_window=(date(2024, 4, 1), date(2024, 9, 30))
    )

    assert snapshot.sample_size == 50
    assert snapshot.insufficient_data is False
    assert snapshot.skill_demands is not None
    assert len(snapshot.skill_demands) > 0

    # Verify percentage calculations are present
    for skill_demand in snapshot.skill_demands:
        assert skill_demand.demand_percentage >= 0.0
        assert skill_demand.demand_percentage <= 100.0
        assert skill_demand.total_postings == 50
        # sample_size is the count of postings containing this specific skill
        assert skill_demand.sample_size <= 50


def test_insufficient_sample_flags_insufficient_data(insufficient_postings):
    """Verify that samples < 30 postings flag insufficient_data=True and suppress percentages."""
    aggregator = MarketAggregator()

    snapshot = aggregator.aggregate_market_demand(
        role_id="role_002",
        postings=insufficient_postings,
        observation_window=(date(2024, 4, 1), date(2024, 9, 30))
    )

    assert snapshot.sample_size == 25
    assert snapshot.insufficient_data is True

    # Critical: No demand percentages should be calculated/shown
    assert snapshot.skill_demands is None or len(snapshot.skill_demands) == 0


def test_exactly_thirty_postings_threshold():
    """Verify that exactly 30 postings passes the threshold."""
    postings = []
    for i in range(30):  # Exactly 30 postings - at threshold
        posting = JobPosting(
            id=f"threshold_posting_{i:03d}",
            title=f"Software Engineer {i}",
            company="Medium Corp",
            posted_date=date.today(),
            skills=["java", "spring", "docker"],
            location="Mashhad",
            remote=i % 3 == 0,
            source="resana"
        )
        postings.append(posting)

    aggregator = MarketAggregator()
    snapshot = aggregator.aggregate_market_demand(
        role_id="role_003",
        postings=postings,
        observation_window=(date(2024, 4, 1), date(2024, 9, 30))
    )

    assert snapshot.sample_size == 30
    assert snapshot.insufficient_data is False  # 30 is sufficient
    assert snapshot.skill_demands is not None
    assert len(snapshot.skill_demands) > 0


def test_twenty_nine_postings_insufficient():
    """Verify that 29 postings (just under threshold) flags insufficient data."""
    postings = []
    for i in range(29):  # 29 postings - just under threshold
        posting = JobPosting(
            id=f"under_threshold_{i:03d}",
            title=f"DevOps Engineer {i}",
            company="Cloud Corp",
            posted_date=date.today(),
            skills=["kubernetes", "terraform", "aws"],
            location="Shiraz",
            remote=i % 4 == 0,
            source="resana"
        )
        postings.append(posting)

    aggregator = MarketAggregator()
    snapshot = aggregator.aggregate_market_demand(
        role_id="role_004",
        postings=postings,
        observation_window=(date(2024, 4, 1), date(2024, 9, 30))
    )

    assert snapshot.sample_size == 29
    assert snapshot.insufficient_data is True  # 29 < 30, insufficient
    assert snapshot.skill_demands is None or len(snapshot.skill_demands) == 0


def test_market_summary_insufficient_data_flag(insufficient_postings):
    """Verify MarketSummary carries insufficient_data flag correctly."""
    aggregator = MarketAggregator()

    snapshot = aggregator.aggregate_market_demand(
        role_id="role_005",
        postings=insufficient_postings,
        observation_window=(date(2024, 4, 1), date(2024, 9, 30))
    )

    market_summary = snapshot.market_summary
    assert market_summary.total_postings == 25
    assert market_summary.insufficient_data is True
    assert market_summary.cities == ["Isfahan"]  # From fixture

    # Remote percentage should still be calculated even with insufficient data
    # (5 out of 25 postings are remote in fixture)
    assert market_summary.remote_percentage == 0.0  # No remote in insufficient_postings fixture


def test_insufficient_data_badge_metadata():
    """Verify that insufficient data includes proper metadata for UI badge display."""
    postings = []
    for i in range(15):  # Very small sample
        posting = JobPosting(
            id=f"tiny_sample_{i:03d}",
            title=f"UI Designer {i}",
            company="Design Studio",
            posted_date=date.today(),
            skills=["figma", "sketch"],
            location="Tabriz",
            remote=False,
            source="resana"
        )
        postings.append(posting)

    aggregator = MarketAggregator()
    snapshot = aggregator.aggregate_market_demand(
        role_id="role_006",
        postings=postings,
        observation_window=(date(2024, 4, 1), date(2024, 9, 30))
    )

    # Should include threshold metadata for frontend badge
    assert snapshot.sample_size == 15
    assert snapshot.insufficient_data is True
    assert snapshot.minimum_sample_threshold == 30  # Should expose threshold for UI
    assert snapshot.data_quality_note == "Sample size below statistical threshold"


def test_aggregation_observation_window():
    """Verify observation window is properly set in market snapshots."""
    aggregator = MarketAggregator()
    window_start = date(2024, 1, 1)
    window_end = date(2024, 6, 30)

    snapshot = aggregator.aggregate_market_demand(
        role_id="role_007",
        postings=[], # Empty postings
        observation_window=(window_start, window_end)
    )

    assert snapshot.observation_window.start_date == window_start
    assert snapshot.observation_window.end_date == window_end
    assert snapshot.sample_size == 0
    assert snapshot.insufficient_data is True
