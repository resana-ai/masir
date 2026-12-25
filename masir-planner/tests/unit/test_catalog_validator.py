"""
Unit tests for closed catalog validation ensuring zero fabricated resources.

Validates that the roadmap planner only uses resources from the active catalog,
never fabricates or invents learning materials, per Constitution Principle IV.
"""

from dataclasses import dataclass
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from planner.engine.catalog_validator import (
    CatalogValidator,
    ResourceValidationError,
)


@dataclass
class MockCatalogResource:
    """Mock catalog resource for testing."""
    id: UUID
    title: str
    resource_type: str  # "course", "book", "video", "tutorial"
    url: str
    status: str  # "active", "inactive", "archived"
    skill_ids: list[UUID]
    difficulty_level: int  # 1-4
    estimated_hours: int
    language: str  # "fa", "en"


class TestCatalogValidator:
    """Test closed catalog validation preventing resource fabrication."""

    @pytest.fixture
    def mock_catalog(self):
        """Mock catalog with sample resources."""
        return [
            MockCatalogResource(
                id=uuid4(),
                title="Python Basics Course",
                resource_type="course",
                url="https://example.com/python-basics",
                status="active",
                skill_ids=[uuid4()],
                difficulty_level=1,
                estimated_hours=40,
                language="en"
            ),
            MockCatalogResource(
                id=uuid4(),
                title="Advanced React Tutorial",
                resource_type="tutorial",
                url="https://example.com/react-advanced",
                status="active",
                skill_ids=[uuid4(), uuid4()],
                difficulty_level=4,
                estimated_hours=25,
                language="en"
            ),
            MockCatalogResource(
                id=uuid4(),
                title="Inactive Course",
                resource_type="course",
                url="https://example.com/inactive",
                status="inactive",
                skill_ids=[uuid4()],
                difficulty_level=2,
                estimated_hours=20,
                language="fa"
            )
        ]

    @pytest.fixture
    def validator(self, mock_catalog):
        """Create catalog validator with mock data."""
        mock_catalog_service = AsyncMock()
        mock_catalog_service.get_active_resources.return_value = [
            r for r in mock_catalog if r.status == "active"
        ]
        mock_catalog_service.get_resource_by_id.side_effect = lambda rid: next(
            (r for r in mock_catalog if r.id == rid), None
        )

        return CatalogValidator(catalog_service=mock_catalog_service)

    @pytest.mark.asyncio
    async def test_validate_only_active_resources(self, validator, mock_catalog):
        """Verify validator only accepts active catalog resources."""
        active_resource_ids = [
            r.id for r in mock_catalog if r.status == "active"
        ]
        inactive_resource_id = next(
            r.id for r in mock_catalog if r.status == "inactive"
        )

        # Should accept active resources
        valid_resources = await validator.validate_resource_list(active_resource_ids)
        assert len(valid_resources) == 2
        assert all(r.status == "active" for r in valid_resources)

        # Should reject inactive resources
        with pytest.raises(ResourceValidationError) as exc_info:
            await validator.validate_resource_list([inactive_resource_id])
        assert "inactive or archived" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_reject_fabricated_resource_ids(self, validator):
        """Verify validator rejects non-existent (fabricated) resource IDs."""
        fabricated_id = uuid4()  # Not in catalog

        with pytest.raises(ResourceValidationError) as exc_info:
            await validator.validate_resource_list([fabricated_id])
        assert "not found in catalog" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_skill_coverage_validation(self, validator, mock_catalog):
        """Verify resources actually cover the required skills."""
        target_skill_id = uuid4()

        # Mock a resource that claims to cover the target skill
        covering_resource = MockCatalogResource(
            id=uuid4(),
            title="Skill Coverage Course",
            resource_type="course",
            url="https://example.com/skill-course",
            status="active",
            skill_ids=[target_skill_id],
            difficulty_level=2,
            estimated_hours=30,
            language="fa"
        )

        validator.catalog_service.get_resources_for_skill.return_value = [covering_resource]

        # Should find resources that actually cover the skill
        matching_resources = await validator.find_resources_for_skill(target_skill_id)
        assert len(matching_resources) == 1
        assert target_skill_id in matching_resources[0].skill_ids

    @pytest.mark.asyncio
    async def test_zero_fabrication_guarantee(self, validator):
        """Verify validator never returns resources not in original catalog."""
        # Request resources for skills with no coverage
        orphan_skill_id = uuid4()

        validator.catalog_service.get_resources_for_skill.return_value = []

        # Should return empty list, never fabricate resources
        matching_resources = await validator.find_resources_for_skill(orphan_skill_id)
        assert matching_resources == []

        # Should not hallucinate or create placeholder resources
        assert len(matching_resources) == 0

    def test_resource_url_accessibility_check(self, validator, mock_catalog):
        """Verify all resources have Iran-accessible URLs."""
        for resource in mock_catalog:
            if resource.status == "active":
                # Constitution Principle III: Iran-accessible resources only
                assert not any(blocked_domain in resource.url for blocked_domain in [
                    "youtube.com",  # Often blocked
                    "coursera.org", # US-specific access issues
                    "udacity.com"   # Regional restrictions
                ])

    @pytest.mark.asyncio
    async def test_language_preference_filtering(self, validator, mock_catalog):
        """Verify Persian-first resource selection per Constitution Principle III."""
        skill_id = uuid4()

        # Mock resources in both languages for the same skill
        persian_resource = MockCatalogResource(
            id=uuid4(),
            title="دوره Python فارسی",
            resource_type="course",
            url="https://faradars.org/python",
            status="active",
            skill_ids=[skill_id],
            difficulty_level=1,
            estimated_hours=35,
            language="fa"
        )

        english_resource = MockCatalogResource(
            id=uuid4(),
            title="English Python Course",
            resource_type="course",
            url="https://example.com/python",
            status="active",
            skill_ids=[skill_id],
            difficulty_level=1,
            estimated_hours=40,
            language="en"
        )

        validator.catalog_service.get_resources_for_skill.return_value = [
            persian_resource, english_resource
        ]

        # Should prefer Persian resources when available
        preferred_resources = await validator.get_preferred_resources(
            skill_id, prefer_language="fa"
        )

        assert len(preferred_resources) >= 1
        # Persian resource should be ranked higher
        assert preferred_resources[0].language == "fa"

    @pytest.mark.asyncio
    async def test_difficulty_progression_validation(self, validator, mock_catalog):
        """Verify resource difficulty aligns with skill level requirements."""
        beginner_skill_level = 1
        advanced_skill_level = 4

        # Should not recommend advanced resources for beginner skills
        resources = await validator.filter_by_difficulty(
            mock_catalog, max_difficulty=beginner_skill_level
        )

        assert all(r.difficulty_level <= beginner_skill_level for r in resources)

        # Should include advanced resources for advanced skills
        advanced_resources = await validator.filter_by_difficulty(
            mock_catalog, max_difficulty=advanced_skill_level
        )

        assert any(r.difficulty_level == advanced_skill_level for r in advanced_resources)
