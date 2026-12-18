"""
Catalog validation engine ensuring zero fabricated learning resources.

Validates that roadmap milestones only use active, Iran-accessible resources from
the verified catalog, strictly adhering to Constitution Principle IV.
"""

from dataclasses import dataclass
from typing import Any, ClassVar
from uuid import UUID


class ResourceValidationError(Exception):
    """Raised when resource validation fails."""
    pass


@dataclass
class CatalogResource:
    """Learning resource from the verified catalog."""
    id: UUID
    title: str
    resource_type: str  # "course", "book", "video", "tutorial"
    url: str
    status: str  # "active", "inactive", "archived"
    skill_ids: list[UUID]
    difficulty_level: int  # 1-4
    estimated_hours: int | None
    language: str  # "fa", "en"
    provider: str | None = None
    is_free: bool = True
    iran_accessible: bool = True


@dataclass
class ValidatedResource:
    """Resource that has passed all validation checks."""
    resource: CatalogResource
    validation_timestamp: str
    checks_passed: list[str]


class CatalogValidator:
    """
    Validates learning resources against the closed catalog.

    Guarantees zero hallucinations or fabricated resources in roadmaps.
    """

    # Blocked domains with known access issues in Iran
    BLOCKED_DOMAINS: ClassVar[set[str]] = {
        "youtube.com",
        "youtu.be",
        "coursera.org",
        "udacity.com",
        "edx.org",
        "pluralsight.com",
        "linkedin.com/learning"
    }

    def __init__(self, catalog_service: Any | None = None):
        """
        Initialize catalog validator.

        Args:
            catalog_service: Service providing access to verified catalog
        """
        self.catalog_service = catalog_service

    async def validate_resource_list(
        self, resource_ids: list[UUID]
    ) -> list[CatalogResource]:
        """
        Validate a list of resource IDs against the active catalog.

        Args:
            resource_ids: List of UUIDs to validate

        Returns:
            List of validated active CatalogResource objects

        Raises:
            ResourceValidationError: If any resource is invalid, inactive, or not found
        """
        if not resource_ids:
            return []

        validated_resources = []

        for resource_id in resource_ids:
            # Check if resource exists in catalog
            resource = await self.get_resource_by_id(resource_id)
            if not resource:
                raise ResourceValidationError(
                    f"Resource '{resource_id}' not found in catalog (fabricated resource rejected)"
                )

            # Check active status
            if resource.status != "active":
                raise ResourceValidationError(
                    f"Resource '{resource.title}' ({resource_id}) is inactive or archived"
                )

            # Validate Iran accessibility
            if not self.is_iran_accessible(resource.url):
                raise ResourceValidationError(
                    f"Resource '{resource.title}' ({resource.url}) is not Iran-accessible"
                )

            validated_resources.append(resource)

        return validated_resources

    async def get_resource_by_id(self, resource_id: UUID) -> CatalogResource | None:
        """Fetch resource by ID from catalog service."""
        if not self.catalog_service:
            return None

        # Call catalog service if available
        if hasattr(self.catalog_service, 'get_resource_by_id'):
            found: CatalogResource | None = await self.catalog_service.get_resource_by_id(resource_id)
            return found

        return None

    async def find_resources_for_skill(
        self, skill_id: UUID, max_results: int = 5
    ) -> list[CatalogResource]:
        """
        Find active catalog resources that cover a specific skill.

        Args:
            skill_id: Target skill UUID
            max_results: Maximum number of resources to return

        Returns:
            List of matching active CatalogResource objects (never fabricated)
        """
        if not self.catalog_service:
            return []

        if hasattr(self.catalog_service, 'get_resources_for_skill'):
            resources = await self.catalog_service.get_resources_for_skill(skill_id)
            # Filter active and accessible only
            valid_resources = [
                r for r in resources
                if getattr(r, 'status', 'active') == 'active'
                and self.is_iran_accessible(getattr(r, 'url', ''))
            ]
            return valid_resources[:max_results]

        return []

    async def get_preferred_resources(
        self,
        skill_id: UUID,
        prefer_language: str = "fa",
        max_results: int = 3
    ) -> list[CatalogResource]:
        """
        Get preferred resources for a skill, prioritizing specified language.

        Persian-first per Constitution Principle III.

        Args:
            skill_id: Target skill UUID
            prefer_language: Preferred language code ("fa" or "en")
            max_results: Maximum results

        Returns:
            Sorted list of resources with preferred language first
        """
        resources = await self.find_resources_for_skill(skill_id, max_results=10)

        # Sort by language preference, then difficulty/quality
        def sort_key(resource: Any) -> Any:
            # 0 for preferred language (comes first), 1 for other
            lang_priority = 0 if getattr(resource, 'language', 'en') == prefer_language else 1
            difficulty = getattr(resource, 'difficulty_level', 2)
            return (lang_priority, difficulty)

        sorted_resources = sorted(resources, key=sort_key)
        return sorted_resources[:max_results]

    def is_iran_accessible(self, url: str) -> bool:
        """
        Check if URL is accessible from Iran.

        Constitutional Principle III compliance.

        Args:
            url: Resource URL to check

        Returns:
            True if accessible, False if blocked/restricted
        """
        if not url:
            return False

        # Check against known blocked domains
        return all(blocked_domain not in url.lower() for blocked_domain in self.BLOCKED_DOMAINS)

    async def filter_by_difficulty(
        self, resources: list[Any], max_difficulty: int
    ) -> list[Any]:
        """
        Filter resources by maximum difficulty level.

        Args:
            resources: List of resources
            max_difficulty: Maximum allowed difficulty (1-4)

        Returns:
            Filtered list of resources
        """
        return [
            r for r in resources
            if getattr(r, 'difficulty_level', 1) <= max_difficulty
        ]

    def create_resource_reference(
        self, resource: CatalogResource, priority: int = 1
    ) -> dict[str, Any]:
        """
        Create a validated reference dictionary for roadmap milestones.

        Args:
            resource: Validated catalog resource
            priority: Recommendation priority (1=essential, 2=recommended, 3=optional)

        Returns:
            Dictionary suitable for JSON storage in milestone
        """
        return {
            "resource_id": str(resource.id),
            "title": resource.title,
            "resource_type": resource.resource_type,
            "url": resource.url,
            "language": resource.language,
            "estimated_hours": resource.estimated_hours,
            "priority": priority,
            "is_free": getattr(resource, 'is_free', True)
        }
