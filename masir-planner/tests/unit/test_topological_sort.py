"""
Unit tests for prerequisite topological sorting and milestone swap validation.

Tests the prerequisite dependency resolver that ensures skills are learned in
the correct order and validates that milestone reordering respects dependencies.
"""

from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest

from planner.engine.prerequisite_resolver import (
    CircularDependencyError,
    PrerequisiteResolver,
    PrerequisiteViolationError,
)


@dataclass
class MockSkill:
    """Mock skill for testing prerequisite resolution."""
    id: UUID
    name: str
    prerequisites: list[UUID]
    estimated_hours: int
    difficulty_level: int


class TestTopologicalSort:
    """Test prerequisite topological sorting and validation."""

    @pytest.fixture
    def resolver(self):
        """Create prerequisite resolver for testing."""
        return PrerequisiteResolver()

    @pytest.fixture
    def linear_prerequisites(self):
        """Simple linear prerequisite chain: A → B → C → D."""
        skill_a = MockSkill(uuid4(), "Basic Programming", [], 40, 1)
        skill_b = MockSkill(uuid4(), "OOP Concepts", [skill_a.id], 60, 2)
        skill_c = MockSkill(uuid4(), "Design Patterns", [skill_b.id], 80, 3)
        skill_d = MockSkill(uuid4(), "Advanced Architecture", [skill_c.id], 100, 4)

        return [skill_a, skill_b, skill_c, skill_d]

    @pytest.fixture
    def branched_prerequisites(self):
        """Branched prerequisites: A → B, A → C, B+C → D."""
        skill_a = MockSkill(uuid4(), "Programming Fundamentals", [], 50, 1)
        skill_b = MockSkill(uuid4(), "Data Structures", [skill_a.id], 70, 2)
        skill_c = MockSkill(uuid4(), "Algorithms", [skill_a.id], 70, 2)
        skill_d = MockSkill(uuid4(), "Advanced Problem Solving", [skill_b.id, skill_c.id], 90, 3)

        return [skill_a, skill_b, skill_c, skill_d]

    @pytest.fixture
    def circular_prerequisites(self):
        """Circular dependencies: A → B → C → A (invalid)."""
        skill_a = MockSkill(uuid4(), "Skill A", [], 40, 1)
        skill_b = MockSkill(uuid4(), "Skill B", [skill_a.id], 50, 2)
        skill_c = MockSkill(uuid4(), "Skill C", [skill_b.id], 60, 2)

        # Create circular dependency
        skill_a.prerequisites = [skill_c.id]

        return [skill_a, skill_b, skill_c]

    def test_linear_topological_sort(self, resolver, linear_prerequisites):
        """Verify linear prerequisite chains are sorted correctly."""
        sorted_skills = resolver.topological_sort(linear_prerequisites)

        # Should be ordered A → B → C → D
        skill_names = [skill.name for skill in sorted_skills]
        expected_order = [
            "Basic Programming",
            "OOP Concepts",
            "Design Patterns",
            "Advanced Architecture"
        ]

        assert skill_names == expected_order

    def test_branched_topological_sort(self, resolver, branched_prerequisites):
        """Verify branched prerequisites allow parallel learning paths."""
        sorted_skills = resolver.topological_sort(branched_prerequisites)

        # A must come first
        assert sorted_skills[0].name == "Programming Fundamentals"

        # B and C can be in either order (both depend only on A)
        middle_skills = {sorted_skills[1].name, sorted_skills[2].name}
        expected_middle = {"Data Structures", "Algorithms"}
        assert middle_skills == expected_middle

        # D must come last (depends on both B and C)
        assert sorted_skills[3].name == "Advanced Problem Solving"

    def test_circular_dependency_detection(self, resolver, circular_prerequisites):
        """Verify circular dependencies are detected and rejected."""
        with pytest.raises(CircularDependencyError) as exc_info:
            resolver.topological_sort(circular_prerequisites)

        assert "circular dependency" in str(exc_info.value).lower()

    def test_missing_prerequisite_detection(self, resolver):
        """Verify missing prerequisites are detected."""
        orphan_skill = MockSkill(
            uuid4(),
            "Advanced Skill",
            [uuid4()],  # References non-existent prerequisite
            80,
            3
        )

        with pytest.raises(PrerequisiteViolationError) as exc_info:
            resolver.topological_sort([orphan_skill])

        assert "missing prerequisite" in str(exc_info.value).lower()

    def test_dependency_levels_calculation(self, resolver, branched_prerequisites):
        """Verify dependency levels are calculated correctly."""
        dependency_levels = resolver.calculate_dependency_levels(branched_prerequisites)

        # Level 0: No prerequisites
        level_0 = [skill.name for skill in dependency_levels[0]]
        assert level_0 == ["Programming Fundamentals"]

        # Level 1: Depends on level 0
        level_1_names = {skill.name for skill in dependency_levels[1]}
        assert level_1_names == {"Data Structures", "Algorithms"}

        # Level 2: Depends on level 1
        level_2 = [skill.name for skill in dependency_levels[2]]
        assert level_2 == ["Advanced Problem Solving"]

    def test_milestone_swap_validation(self, resolver, linear_prerequisites):
        """Verify milestone swapping respects prerequisite constraints."""
        # Try to swap positions 1 and 2 (should fail - breaks prerequisites)
        with pytest.raises(PrerequisiteViolationError):
            resolver.validate_milestone_swap(
                skills=linear_prerequisites,
                from_position=1,  # "OOP Concepts"
                to_position=2     # "Design Patterns" position
            )

    def test_valid_milestone_reordering(self, resolver, branched_prerequisites):
        """Verify valid milestone reorderings are allowed."""
        # Should be able to swap B and C (both at same dependency level)
        reordered = resolver.validate_and_reorder_milestones(
            skills=branched_prerequisites,
            new_order=[0, 2, 1, 3]  # A, C, B, D instead of A, B, C, D
        )

        assert reordered[1].name == "Algorithms"  # C moved to position 1
        assert reordered[2].name == "Data Structures"  # B moved to position 2

        # Prerequisites should still be satisfied
        assert resolver.validate_prerequisites(reordered)

    def test_parallel_learning_optimization(self, resolver, branched_prerequisites):
        """Verify parallel skills can be scheduled simultaneously."""
        parallel_groups = resolver.identify_parallel_groups(branched_prerequisites)

        # Should identify that B and C can be learned in parallel
        assert len(parallel_groups) >= 2

        # Find the group containing B and C
        parallel_bc_group = None
        for group in parallel_groups:
            skill_names = {skill.name for skill in group}
            if "Data Structures" in skill_names and "Algorithms" in skill_names:
                parallel_bc_group = skill_names
                break

        assert parallel_bc_group == {"Data Structures", "Algorithms"}

    def test_prerequisite_boost_calculation(self, resolver, branched_prerequisites):
        """Verify prerequisite boost factors are calculated correctly."""
        boosts = resolver.calculate_prerequisite_boosts(branched_prerequisites)

        # Skills with more dependents should have higher boost
        fundamentals_boost = next(
            boost for skill_id, boost in boosts.items()
            if any(s.id == skill_id and s.name == "Programming Fundamentals"
                  for s in branched_prerequisites)
        )

        # Fundamentals enables both Data Structures and Algorithms
        assert fundamentals_boost > 1.0

    def test_dependency_graph_construction(self, resolver, branched_prerequisites):
        """Verify dependency graph is constructed correctly."""
        graph = resolver.build_dependency_graph(branched_prerequisites)

        # Find fundamentals node
        fundamentals_node = next(
            node for node in graph.nodes
            if node.skill.name == "Programming Fundamentals"
        )

        # Should have 2 direct dependents (Data Structures, Algorithms)
        assert len(fundamentals_node.dependents) == 2

        # Should have no prerequisites
        assert len(fundamentals_node.prerequisites) == 0

    def test_critical_path_identification(self, resolver, linear_prerequisites):
        """Verify critical path through prerequisites is identified."""
        critical_path = resolver.find_critical_path(linear_prerequisites)

        # For linear chain, critical path is the entire sequence
        path_names = [skill.name for skill in critical_path]
        expected_path = [
            "Basic Programming",
            "OOP Concepts",
            "Design Patterns",
            "Advanced Architecture"
        ]

        assert path_names == expected_path

    def test_prerequisite_depth_calculation(self, resolver, branched_prerequisites):
        """Verify prerequisite depth is calculated for scheduling."""
        depths = resolver.calculate_prerequisite_depths(branched_prerequisites)

        # Programming Fundamentals: depth 0 (no prerequisites)
        fundamentals_depth = next(
            depth for skill_id, depth in depths.items()
            if any(s.id == skill_id and s.name == "Programming Fundamentals"
                  for s in branched_prerequisites)
        )
        assert fundamentals_depth == 0

        # Advanced Problem Solving: depth 2 (depends on level 1 skills)
        advanced_depth = next(
            depth for skill_id, depth in depths.items()
            if any(s.id == skill_id and s.name == "Advanced Problem Solving"
                  for s in branched_prerequisites)
        )
        assert advanced_depth == 2

    def test_empty_skill_list_handling(self, resolver):
        """Verify empty skill lists are handled gracefully."""
        sorted_skills = resolver.topological_sort([])
        assert sorted_skills == []

        dependency_levels = resolver.calculate_dependency_levels([])
        assert dependency_levels == {}

    def test_self_prerequisite_detection(self, resolver):
        """Verify self-prerequisites are detected as invalid."""
        skill_id = uuid4()
        self_dependent = MockSkill(
            skill_id,
            "Self Dependent Skill",
            [skill_id],  # Self-prerequisite
            50,
            2
        )

        with pytest.raises(CircularDependencyError):
            resolver.topological_sort([self_dependent])
