"""
Automated counterfactual ranking neutrality test suite.

Complies with Constitution Principle I:
- Affiliate partnerships, commercial commissions, or sponsor relationships
  MUST NEVER factor into resource retrieval or ranking algorithms.
- Mathematically verifies that affiliate status has 0.0 correlation with ranking order.
- Counterfactual test: flipping affiliate flag on identical resources produces zero ranking gain.
"""

import math
from uuid import uuid4

import pytest

from planner.catalog.ranking import (
    NeutralResourceRanker,
    RankingCandidate,
    UserRankingPreferences,
)


def compute_correlation(x_vals: list[float], y_vals: list[float]) -> float:
    """Calculate Pearson correlation coefficient between two lists."""
    n = len(x_vals)
    if n == 0:
        return 0.0

    mean_x = sum(x_vals) / n
    mean_y = sum(y_vals) / n

    numerator = sum((x - mean_x) * (y - mean_y) for x, y in zip(x_vals, y_vals, strict=True))
    denom_x = sum((x - mean_x) ** 2 for x in x_vals)
    denom_y = sum((y - mean_y) ** 2 for y in y_vals)

    if denom_x == 0 or denom_y == 0:
        return 0.0

    return numerator / math.sqrt(denom_x * denom_y)


def test_counterfactual_identical_pair_score():
    """
    Counterfactual test: A resource with identical relevance, quality, language, and format
    must have the exact same ranking score regardless of whether is_affiliate is True or False.
    """
    ranker = NeutralResourceRanker()

    non_affiliate = RankingCandidate(
        id=uuid4(),
        title="دوره پایتون بدون افیلیت",
        relevance_score=0.9,
        quality_score=4.5,
        language="fa",
        format="video",
        access_label="direct",
        is_free=True,
        is_affiliate=False,
    )

    affiliate_twin = RankingCandidate(
        id=uuid4(),
        title="دوره پایتون دارای افیلیت",
        relevance_score=0.9,
        quality_score=4.5,
        language="fa",
        format="video",
        access_label="direct",
        is_free=True,
        is_affiliate=True,
    )

    score_non_affiliate = ranker.compute_score(non_affiliate)
    score_affiliate = ranker.compute_score(affiliate_twin)

    # In neutral mode, scores must be strictly identical
    assert score_non_affiliate == pytest.approx(score_affiliate, abs=1e-6)
    assert score_affiliate - score_non_affiliate == 0.0


def test_counterfactual_zero_correlation_population():
    """
    Across a diverse synthetic population of 100 resources with varying attributes
    and independently assigned affiliate flags, the correlation between affiliate status
    and ranking score must be 0.0.
    """
    ranker = NeutralResourceRanker()
    candidates = []

    languages = ["fa", "en", "mixed"]
    formats = ["video", "text", "interactive", "book"]
    access_labels = ["direct", "limited", "fx_payment"]

    # Generate balanced synthetic candidates with counterfactual pairs
    for i in range(60):
        for is_affiliate in (True, False):
            candidate = RankingCandidate(
                id=uuid4(),
                title=f"Resource {i}_{is_affiliate}",
                relevance_score=(i % 10) / 10.0,
                quality_score=1.0 + ((i * 3) % 40) / 10.0,
                language=languages[i % len(languages)],
                format=formats[i % len(formats)],
                access_label=access_labels[i % len(access_labels)],
                is_free=(i % 3 == 0),
                is_affiliate=is_affiliate,
            )
            candidates.append(candidate)

    # Evaluate neutral ranking
    affiliate_indicators = [1.0 if c.is_affiliate else 0.0 for c in candidates]
    scores = [ranker.compute_score(c) for c in candidates]

    # Calculate correlation between affiliate status and score
    correlation = compute_correlation(affiliate_indicators, scores)
    assert abs(correlation) == pytest.approx(0.0, abs=1e-5)


def test_user_preference_prefer_non_affiliate():
    """
    When user explicitly chooses 'prefer_non_affiliate', affiliate resources must
    receive a penalty, never an advantage.
    """
    ranker = NeutralResourceRanker()
    prefs = UserRankingPreferences(prefer_non_affiliate=True)

    non_affiliate = RankingCandidate(
        id=uuid4(),
        title="دوره بدون افیلیت",
        relevance_score=0.8,
        quality_score=4.0,
        language="fa",
        format="video",
        access_label="direct",
        is_free=True,
        is_affiliate=False,
    )

    affiliate = RankingCandidate(
        id=uuid4(),
        title="دوره همراه با افیلیت",
        relevance_score=0.8,
        quality_score=4.0,
        language="fa",
        format="video",
        access_label="direct",
        is_free=True,
        is_affiliate=True,
    )

    score_clean = ranker.compute_score(non_affiliate, prefs)
    score_aff = ranker.compute_score(affiliate, prefs)

    assert score_clean > score_aff
    assert score_aff <= score_clean - 0.40


def test_affiliate_weight_constant_is_strictly_zero():
    """Guarantees the architectural constant for affiliate weight remains 0.0."""
    assert NeutralResourceRanker.WEIGHT_AFFILIATE == 0.0
