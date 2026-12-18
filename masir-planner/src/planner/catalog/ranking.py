"""
Commercially neutral resource ranking engine for Masir.

Strictly complies with Constitution Principle I:
- Affiliate partnerships, commercial commissions, or sponsor relationships
  MUST NEVER factor into ranking algorithms (affiliate_weight = 0.0).
- Ranking is computed solely from:
  1. Skill relevance (relevance_score)
  2. Resource quality (quality_score)
  3. Language alignment (Persian-first / user language preference)
  4. Format preference (video, text, interactive, book)
  5. Iran accessibility level (direct > limited > fx_payment)
"""

from dataclasses import dataclass
from typing import ClassVar
from uuid import UUID


@dataclass
class RankingCandidate:
    """Resource candidate evaluated for ranking."""

    id: UUID
    title: str
    relevance_score: float  # 0.0 to 1.0
    quality_score: float  # 1.0 to 5.0
    language: str  # "fa", "en", "mixed"
    format: str  # "video", "text", "interactive", "book"
    access_label: str  # "direct", "limited", "fx_payment", "unchecked"
    is_free: bool
    is_affiliate: bool
    status: str = "active"  # "active", "broken", "blocked"


@dataclass
class UserRankingPreferences:
    """User preferences for resource selection."""

    preferred_language: str = "fa"
    preferred_format: str | None = None
    free_first: bool = True
    prefer_non_affiliate: bool = False


class NeutralResourceRanker:
    """
    Ranks learning resources with guaranteed zero commercial/affiliate bias.
    """

    # Strictly enforced weights summing to 1.0
    # COMMERCIAL AFFILIATE WEIGHT IS MANDATED TO BE 0.0
    WEIGHT_RELEVANCE = 0.35
    WEIGHT_QUALITY = 0.30
    WEIGHT_ACCESSIBILITY = 0.20
    WEIGHT_LANGUAGE = 0.10
    WEIGHT_FORMAT = 0.05
    WEIGHT_AFFILIATE = 0.0  # NON-NEGOTIABLE ZERO BIAS

    # Accessibility scale
    ACCESSIBILITY_SCORES: ClassVar[dict[str, float]] = {
        "direct": 1.0,
        "limited": 0.5,
        "unchecked": 0.5,
        "fx_payment": 0.2,
    }

    def compute_score(
        self,
        candidate: RankingCandidate,
        preferences: UserRankingPreferences | None = None,
    ) -> float:
        """
        Calculate deterministic neutral ranking score (0.0 to 1.0).

        Affiliate status has zero positive weight in the ranking score.
        """
        if candidate.status != "active":
            return -1.0  # Broken or blocked resources never rank

        prefs = preferences or UserRankingPreferences()

        # 1. Relevance: 0.0 to 1.0
        relevance_norm = max(0.0, min(1.0, candidate.relevance_score))

        # 2. Quality: 1.0 to 5.0 -> normalize to 0.0 to 1.0
        quality_norm = max(0.0, min(1.0, (candidate.quality_score - 1.0) / 4.0))

        # 3. Accessibility from Iran
        access_norm = self.ACCESSIBILITY_SCORES.get(candidate.access_label, 0.5)

        # 4. Language match (Persian-first default)
        if candidate.language == prefs.preferred_language:
            lang_norm = 1.0
        elif candidate.language == "mixed":
            lang_norm = 0.7
        else:
            lang_norm = 0.4

        # 5. Format match
        format_norm = 1.0 if prefs.preferred_format is None or candidate.format == prefs.preferred_format else 0.5

        # Base neutral score
        score = (
            self.WEIGHT_RELEVANCE * relevance_norm
            + self.WEIGHT_QUALITY * quality_norm
            + self.WEIGHT_ACCESSIBILITY * access_norm
            + self.WEIGHT_LANGUAGE * lang_norm
            + self.WEIGHT_FORMAT * format_norm
            + self.WEIGHT_AFFILIATE * (1.0 if candidate.is_affiliate else 0.0)
        )

        # Preference adjustments (user-directed only):
        # Boost free resources if user requested free_first
        if prefs.free_first and candidate.is_free:
            score += 0.05

        # If user explicitly opted out of affiliate links, penalize affiliate resources
        if prefs.prefer_non_affiliate and candidate.is_affiliate:
            score -= 0.50

        return score

    def rank_resources(
        self,
        candidates: list[RankingCandidate],
        preferences: UserRankingPreferences | None = None,
    ) -> list[tuple[RankingCandidate, float]]:
        """
        Rank candidate resources in descending order of neutral score.
        Filters out inactive or broken resources.
        """
        active_candidates = [c for c in candidates if c.status == "active"]

        scored = [
            (candidate, self.compute_score(candidate, preferences))
            for candidate in active_candidates
        ]

        # Sort primarily by score descending, secondary tie-breaker by quality
        scored.sort(key=lambda item: (item[1], item[0].quality_score), reverse=True)
        return scored
