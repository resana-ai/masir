"""
Prerequisite dependency resolver and topological sorter for learning roadmaps.

Ensures skills are learned in the correct prerequisite order, detects circular
dependencies, calculates dependency levels, and validates milestone reordering.
"""

from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

import networkx as nx


class PrerequisiteError(Exception):
    """Base exception for prerequisite resolution errors."""
    pass


class CircularDependencyError(PrerequisiteError):
    """Raised when a circular dependency is detected."""
    pass


class PrerequisiteViolationError(PrerequisiteError):
    """Raised when prerequisite constraints are violated."""
    pass


@dataclass
class SkillNode:
    """Node representing a skill in the dependency graph."""
    id: UUID
    name: str
    estimated_hours: int
    difficulty_level: int
    prerequisites: list[UUID] = field(default_factory=list)
    dependents: list[UUID] = field(default_factory=list)
    level: int = 0  # Dependency depth level
    skill: Any = None

    def __post_init__(self) -> None:
        if self.skill is None:
            self.skill = self


class NodeCollection(dict[UUID, Any]):
    """Dict mapping UUID -> SkillNode that iterates over values."""
    def __iter__(self) -> Iterator[Any]:
        return iter(self.values())


@dataclass
class DependencyGraph:
    """Graph of skill prerequisite dependencies."""
    nodes: NodeCollection = field(default_factory=NodeCollection)
    edges: list[tuple[UUID, UUID]] = field(default_factory=list)  # (prereq, dependent)


class PrerequisiteResolver:
    """
    Resolves prerequisite dependencies and sorts skills topologically.

    Guarantees deterministic, prerequisite-safe ordering for learning milestones.
    """

    PREREQUISITE_BOOST_PER_CHILD = 0.2
    MAX_PREREQUISITE_BOOST = 2.0

    def __init__(self) -> None:
        """Initialize the prerequisite resolver."""
        pass

    def build_dependency_graph(self, skills: list[Any]) -> DependencyGraph:
        """
        Build a directed dependency graph from a list of skills.

        Args:
            skills: List of skill objects with id, name, and prerequisites

        Returns:
            DependencyGraph representation
        """
        graph = DependencyGraph()

        # First pass: create all nodes
        for skill in skills:
            node = SkillNode(
                id=skill.id,
                name=getattr(skill, 'name', str(skill.id)),
                estimated_hours=getattr(skill, 'estimated_hours', 40),
                difficulty_level=getattr(skill, 'difficulty_level', 1),
                prerequisites=list(getattr(skill, 'prerequisites', [])),
                skill=skill
            )
            graph.nodes[skill.id] = node

        # Second pass: establish edges and validate prerequisites exist
        for skill in skills:
            for prereq_id in getattr(skill, 'prerequisites', []):
                if prereq_id == skill.id:
                    raise CircularDependencyError(
                        f"Skill '{skill.name}' cannot be a prerequisite of itself"
                    )

                if prereq_id not in graph.nodes:
                    raise PrerequisiteViolationError(
                        f"Missing prerequisite: Skill '{skill.name}' requires non-existent skill ID '{prereq_id}'"
                    )

                # Add directed edge from prerequisite to dependent
                graph.edges.append((prereq_id, skill.id))
                graph.nodes[prereq_id].dependents.append(skill.id)

        return graph

    def topological_sort(self, skills: list[Any]) -> list[Any]:
        """
        Sort skills in prerequisite order using topological sorting.

        Args:
            skills: List of skills to sort

        Returns:
            Sorted list where prerequisites always appear before dependents

        Raises:
            CircularDependencyError: If a cycle exists in prerequisites
            PrerequisiteViolationError: If a required prerequisite is missing
        """
        if not skills:
            return []

        # Build networkx DiGraph for robust topological analysis
        G: Any = nx.DiGraph()

        # Map to preserve original skill objects
        skill_map = {skill.id: skill for skill in skills}

        # Add nodes
        for skill in skills:
            G.add_node(skill.id, skill=skill)

        # Add edges (prerequisite -> dependent)
        for skill in skills:
            prereqs = getattr(skill, 'prerequisites', [])
            for prereq_id in prereqs:
                if prereq_id == skill.id:
                    raise CircularDependencyError(
                        f"Self-prerequisite detected for skill {getattr(skill, 'name', skill.id)}"
                    )

                if prereq_id not in skill_map:
                    raise PrerequisiteViolationError(
                        f"Missing prerequisite {prereq_id} for skill {getattr(skill, 'name', skill.id)}"
                    )

                G.add_edge(prereq_id, skill.id)

        # Check for circular dependencies
        try:
            cycles = list(nx.simple_cycles(G))
            if cycles:
                cycle_names = []
                for cycle in cycles:
                    names = [getattr(skill_map[node_id], 'name', str(node_id)) for node_id in cycle]
                    cycle_names.append(" -> ".join(names))
                raise CircularDependencyError(
                    f"Circular dependency detected: {'; '.join(cycle_names)}"
                )
        except nx.NetworkXNoCycle:
            pass  # No cycles found, which is expected

        # Perform topological sort
        try:
            sorted_node_ids = list(nx.topological_sort(G))
            return [skill_map[node_id] for node_id in sorted_node_ids]
        except nx.NetworkXUnfeasible as e:
            raise CircularDependencyError(f"Circular dependency in prerequisites: {e}") from e

    def calculate_dependency_levels(self, skills: list[Any]) -> dict[int, list[Any]]:
        """
        Group skills by dependency depth level for parallel learning paths.

        Level 0: Skills with no prerequisites (can start immediately)
        Level 1: Skills whose prerequisites are all in Level 0
        Level N: Skills whose prerequisites are all in Levels < N

        Args:
            skills: List of skills

        Returns:
            Dict mapping level number to list of skills at that level
        """
        if not skills:
            return {}

        # First sort to ensure valid DAG
        sorted_skills = self.topological_sort(skills)
        skill_map = {skill.id: skill for skill in skills}

        # Calculate levels using longest path from any root
        levels: dict[UUID, int] = {}

        for skill in sorted_skills:
            prereqs = getattr(skill, 'prerequisites', [])
            if not prereqs:
                levels[skill.id] = 0
            else:
                max_prereq_level = max(levels[prereq_id] for prereq_id in prereqs)
                levels[skill.id] = max_prereq_level + 1

        # Group by level
        result: dict[int, list[Any]] = {}
        for skill_id, level in levels.items():
            if level not in result:
                result[level] = []
            result[level].append(skill_map[skill_id])

        return result

    def validate_milestone_swap(
        self, skills: list[Any], from_position: int, to_position: int
    ) -> bool:
        """
        Validate whether swapping two milestone positions violates prerequisites.

        Args:
            skills: Currently ordered list of skills
            from_position: Original index
            to_position: Target index

        Returns:
            True if swap is valid

        Raises:
            PrerequisiteViolationError: If swap breaks prerequisite order
        """
        if from_position == to_position:
            return True

        if from_position < 0 or from_position >= len(skills):
            raise IndexError("from_position out of bounds")
        if to_position < 0 or to_position >= len(skills):
            raise IndexError("to_position out of bounds")

        # Create temporary reordered list
        test_skills = skills.copy()
        test_skills[from_position], test_skills[to_position] = (
            test_skills[to_position], test_skills[from_position]
        )

        # Validate that prerequisites are satisfied in new order
        seen_skill_ids: set[UUID] = set()

        for index, skill in enumerate(test_skills):
            prereqs = getattr(skill, 'prerequisites', [])
            for prereq_id in prereqs:
                if prereq_id not in seen_skill_ids:
                    # Prerequisite appears AFTER this skill - violation!
                    skill_name = getattr(skill, 'name', str(skill.id))
                    prereq_skill = next((s for s in skills if s.id == prereq_id), None)
                    prereq_name = getattr(prereq_skill, 'name', str(prereq_id)) if prereq_skill else str(prereq_id)

                    raise PrerequisiteViolationError(
                        f"Prerequisite violation: '{skill_name}' (position {index}) requires '{prereq_name}' which appears later"
                    )

            seen_skill_ids.add(skill.id)

        return True

    def validate_and_reorder_milestones(
        self, skills: list[Any], new_order: list[int]
    ) -> list[Any]:
        """
        Reorder milestones according to new indices and validate prerequisites.

        Args:
            skills: Original skill list
            new_order: List of indices representing the new order

        Returns:
            Reordered skill list if valid

        Raises:
            PrerequisiteViolationError: If new order violates prerequisites
        """
        if len(new_order) != len(skills):
            raise ValueError("new_order length must match skills length")

        # Create reordered list
        reordered = [skills[i] for i in new_order]

        # Validate prerequisites in new order
        if not self.validate_prerequisites(reordered):
            raise PrerequisiteViolationError("New milestone order violates prerequisite constraints")

        return reordered

    def validate_prerequisites(self, ordered_skills: list[Any]) -> bool:
        """
        Verify that all prerequisites are satisfied in the given order.

        Args:
            ordered_skills: Skills in their current sequence

        Returns:
            True if all prerequisites appear before their dependents
        """
        seen_skill_ids: set[UUID] = set()

        for skill in ordered_skills:
            prereqs = getattr(skill, 'prerequisites', [])
            for prereq_id in prereqs:
                if prereq_id not in seen_skill_ids:
                    return False
            seen_skill_ids.add(skill.id)

        return True

    def identify_parallel_groups(self, skills: list[Any]) -> list[list[Any]]:
        """
        Identify groups of skills that can be learned in parallel.

        Returns:
            List of skill groups, where skills within each group can be learned together
        """
        dependency_levels = self.calculate_dependency_levels(skills)
        return [dependency_levels[level] for level in sorted(dependency_levels.keys())]

    def calculate_prerequisite_boosts(self, skills: list[Any]) -> dict[UUID, float]:
        """
        Calculate prerequisite boost factor for each skill.

        Skills that unblock more downstream skills get higher priority boosts.
        Formula: 1.0 + min(unblocks_count * 0.2, 1.0), capped at 2.0

        Args:
            skills: List of skills

        Returns:
            Dict mapping skill_id to prerequisite boost multiplier (1.0 to 2.0)
        """
        if not skills:
            return {}

        graph = self.build_dependency_graph(skills)
        boosts: dict[UUID, float] = {}

        for skill_id, _ in graph.nodes.items():
            # Count all downstream dependents (transitive closure)
            downstream_count = self._count_downstream_dependents(graph, skill_id)
            boost = 1.0 + min(
                downstream_count * self.PREREQUISITE_BOOST_PER_CHILD,
                self.MAX_PREREQUISITE_BOOST - 1.0
            )
            boosts[skill_id] = min(boost, self.MAX_PREREQUISITE_BOOST)

        return boosts

    def _count_downstream_dependents(
        self, graph: DependencyGraph, skill_id: UUID, visited: set[UUID] | None = None
    ) -> int:
        """Count total downstream dependents recursively."""
        if visited is None:
            visited = set()

        if skill_id in visited:
            return 0

        visited.add(skill_id)
        count = 0

        if skill_id in graph.nodes:
            for dependent_id in graph.nodes[skill_id].dependents:
                count += 1 + self._count_downstream_dependents(graph, dependent_id, visited)

        return count

    def find_critical_path(self, skills: list[Any]) -> list[Any]:
        """
        Find the critical path (longest prerequisite chain by estimated hours).

        Args:
            skills: List of skills

        Returns:
            List of skills forming the critical path
        """
        if not skills:
            return []

        # Build graph with hours as weights
        G: Any = nx.DiGraph()
        skill_map = {skill.id: skill for skill in skills}

        for skill in skills:
            hours = getattr(skill, 'estimated_hours', 40)
            G.add_node(skill.id, hours=hours, skill=skill)

        for skill in skills:
            prereqs = getattr(skill, 'prerequisites', [])
            for prereq_id in prereqs:
                if prereq_id in skill_map:
                    # Invert weight for longest path using dag_longest_path
                    hours = getattr(skill, 'estimated_hours', 40)
                    G.add_edge(prereq_id, skill.id, weight=hours)

        # Find longest path
        try:
            path_node_ids = nx.dag_longest_path(G, weight='weight')
            return [skill_map[node_id] for node_id in path_node_ids]
        except (nx.NetworkXError, nx.NetworkXUnfeasible):
            # Fallback to topological sort if longest path fails
            return self.topological_sort(skills)

    def calculate_prerequisite_depths(self, skills: list[Any]) -> dict[UUID, int]:
        """
        Calculate depth (distance from root) for each skill.

        Args:
            skills: List of skills

        Returns:
            Dict mapping skill_id to depth level
        """
        dependency_levels = self.calculate_dependency_levels(skills)
        depths: dict[UUID, int] = {}

        for level, level_skills in dependency_levels.items():
            for skill in level_skills:
                depths[skill.id] = level

        return depths
