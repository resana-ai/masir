"""
Role suggestion engine for recommending career paths based on user skills.

Features:
- Skill-based matching without demographic profiling
- Transparent match reasoning and percentage calculation
- Top 3 suggestions ranked by skill overlap
- Configurable category filtering
- Zero employment probability claims (Constitution compliance)
"""

from dataclasses import dataclass
from uuid import UUID

from planner.models.role_data import RoleData


@dataclass
class RoleSuggestion:
    """Individual role suggestion with transparent matching logic."""

    role_id: UUID
    slug: str
    title_fa: str
    title_en: str
    level: str
    match_reason: str
    shared_skills_count: int
    total_core_skills: int
    match_percentage: float


@dataclass
class SuggestionRequest:
    """Request parameters for role suggestions."""

    user_skills: list[str]
    category: str | None = None
    max_suggestions: int = 3


@dataclass
class SuggestionResponse:
    """Response containing ranked role suggestions with reasoning."""

    suggestions: list[RoleSuggestion]
    total_evaluated: int
    match_criteria: str


class RoleSuggester:
    """
    Suggests career roles based on skill overlap analysis.

    Compliant with Constitution Principle IV:
    - No demographic data used in matching
    - No employment probability claims
    - Transparent mathematical scoring
    """

    def __init__(self, role_catalog: list[RoleData]):
        """
        Initialize suggester with role catalog.

        Args:
            role_catalog: List of available roles with skill requirements
        """
        self.role_catalog = role_catalog
        self._build_skill_index()

    def suggest_roles(self, request: SuggestionRequest) -> SuggestionResponse:
        """
        Generate top role suggestions based on skill matching.

        Args:
            request: User skills and filtering preferences

        Returns:
            Ranked suggestions with transparent match reasoning
        """
        if not request.user_skills:
            return SuggestionResponse(
                suggestions=[],
                total_evaluated=0,
                match_criteria="No skills provided"
            )

        # Normalize user skills for matching
        normalized_user_skills = self._normalize_skills(request.user_skills)

        # Filter roles by category if specified
        candidate_roles = self._filter_by_category(request.category)

        # Score all candidate roles
        scored_suggestions = []
        for role in candidate_roles:
            suggestion = self._score_role_match(role, normalized_user_skills)
            if suggestion:  # Only include if there's some skill overlap
                scored_suggestions.append(suggestion)

        # Rank by match percentage (descending)
        scored_suggestions.sort(key=lambda s: s.match_percentage, reverse=True)

        # Take top N suggestions
        top_suggestions = scored_suggestions[:request.max_suggestions]

        return SuggestionResponse(
            suggestions=top_suggestions,
            total_evaluated=len(candidate_roles),
            match_criteria=f"Skill overlap analysis across {len(candidate_roles)} roles"
        )

    def _score_role_match(
        self, role: RoleData, user_skills: set[str]
    ) -> RoleSuggestion | None:
        """
        Calculate match score between user skills and role requirements.

        Scoring logic:
        - Essential skills weighted more heavily than bonus skills
        - Match percentage = (weighted_matches / total_weighted_requirements) * 100
        - Only suggests roles where user has at least 1 essential skill
        """
        essential_skills = {
            req.skill_name.lower().strip()
            for req in role.skill_requirements
            if req.importance == "essential"
        }
        bonus_skills = {
            req.skill_name.lower().strip()
            for req in role.skill_requirements
            if req.importance == "bonus"
        }

        if not essential_skills:
            # Skip roles with no essential skills defined
            return None

        # Calculate skill overlaps
        essential_matches = user_skills.intersection(essential_skills)
        bonus_matches = user_skills.intersection(bonus_skills)

        # Must have at least one essential skill match to be suggested
        if not essential_matches:
            return None

        # Weighted scoring: essential = 1.0, bonus = 0.3
        essential_weight = 1.0
        bonus_weight = 0.3

        weighted_matches = (
            len(essential_matches) * essential_weight +
            len(bonus_matches) * bonus_weight
        )

        total_weighted_requirements = (
            len(essential_skills) * essential_weight +
            len(bonus_skills) * bonus_weight
        )

        match_percentage = (weighted_matches / total_weighted_requirements) * 100.0

        # Cap at 100% and round to 1 decimal place
        match_percentage = min(100.0, round(match_percentage, 1))

        # Build transparent match reason
        match_reason = self._build_match_reason(
            essential_matches, bonus_matches, essential_skills
        )

        return RoleSuggestion(
            role_id=role.id,
            slug=role.slug,
            title_fa=role.title_fa,
            title_en=role.title_en,
            level=role.level,
            match_reason=match_reason,
            shared_skills_count=len(essential_matches) + len(bonus_matches),
            total_core_skills=len(essential_skills),
            match_percentage=match_percentage,
        )

    def _build_match_reason(
        self,
        essential_matches: set[str],
        bonus_matches: set[str],
        essential_skills: set[str],
    ) -> str:
        """Build human-readable explanation for the match."""
        essential_count = len(essential_matches)
        total_essential = len(essential_skills)
        bonus_count = len(bonus_matches)

        if essential_count == total_essential:
            base = f"You have all {essential_count} essential skills"
        else:
            base = f"You have {essential_count} of {total_essential} essential skills"

        if bonus_count > 0:
            base += f" plus {bonus_count} bonus skills"

        return base

    def _normalize_skills(self, skills: list[str]) -> set[str]:
        """Normalize skill names for consistent matching."""
        normalized = set()
        for skill in skills:
            if skill:
                # Basic normalization: lowercase, strip whitespace
                clean_skill = skill.lower().strip()
                # Handle common variations
                clean_skill = clean_skill.replace("-", " ").replace("_", " ")
                normalized.add(clean_skill)
        return normalized

    def _filter_by_category(self, category: str | None) -> list[RoleData]:
        """Filter role catalog by category if specified."""
        if not category:
            return self.role_catalog

        return [
            role for role in self.role_catalog
            if role.category.lower() == category.lower()
        ]

    def _build_skill_index(self) -> None:
        """Build reverse index of skills to roles for efficient lookup."""
        self.skill_to_roles: dict[str, list[RoleData]] = {}

        for role in self.role_catalog:
            for req in role.skill_requirements:
                skill_key = req.skill_name.lower().strip()
                if skill_key not in self.skill_to_roles:
                    self.skill_to_roles[skill_key] = []
                self.skill_to_roles[skill_key].append(role)

    def get_skills_for_role(self, role_id: UUID) -> list[str]:
        """Get all skill requirements for a specific role."""
        for role in self.role_catalog:
            if role.id == role_id:
                return [req.skill_name for req in role.skill_requirements]
        return []
