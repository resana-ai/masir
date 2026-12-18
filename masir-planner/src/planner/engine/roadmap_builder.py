"""
Deterministic milestone synthesizer and closed catalog resource selector.

Combines prioritized skill gaps, prerequisite topological ordering, and
closed catalog resource matching into structured, achievable milestones.
Strictly adheres to:
- Constitution Principle I: Transparent rationale, range estimates, no guarantees
- Constitution Principle IV: Zero hallucinations, closed catalog validation only
"""

from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID, uuid4

from planner.engine.catalog_validator import CatalogValidator
from planner.engine.prerequisite_resolver import PrerequisiteResolver
from planner.engine.time_estimator import TimeEstimator, WeeklyCapacity


class MilestoneWriter(Protocol):
    """Writes a milestone's title and description. ``None`` means: use the built-in wording."""

    async def synthesize_milestone(
        self,
        *,
        skill_names_fa: list[str],
        skill_names_en: list[str],
        sequence_order: int,
        preferred_language: str,
    ) -> dict[str, str] | None: ...


@dataclass
class PracticeProjectSpec:
    """Hands-on practice project blueprint for milestone consolidation."""
    id: UUID
    title: str
    brief: str
    detailed_requirements: str
    difficulty_level: int
    estimated_hours: int
    reinforced_skill_ids: list[UUID]
    deliverables: list[dict[str, Any]]
    example_projects: list[dict[str, Any]]


@dataclass
class SynthesizedMilestone:
    """Structured learning milestone generated from skill gaps and catalog."""
    id: UUID
    title: str
    description: str
    outcome_statement_fa: str
    outcome_statement_en: str
    sequence_order: int
    prerequisite_milestone_ids: list[UUID]
    skill_ids: list[UUID]
    target_skill_level: int
    estimated_hours_min: int
    estimated_hours_max: int
    learning_resources: list[dict[str, Any]]
    practice_project: PracticeProjectSpec | None = None


@dataclass
class SynthesizedRoadmap:
    """Complete personalized learning roadmap."""
    id: UUID
    goal_id: UUID
    title: str
    description: str
    generation_mode: str  # "full" or "simple"
    estimated_weeks_min: int
    estimated_weeks_max: int
    milestones: list[SynthesizedMilestone]
    summary_statistics: dict[str, Any]


class RoadmapBuilder:
    """
    Synthesizes milestones deterministically from prioritized skill gaps.
    """

    MAX_SKILLS_PER_MILESTONE = 3
    MIN_HOURS_PER_MILESTONE = 15
    MAX_HOURS_PER_MILESTONE = 60

    def __init__(
        self,
        resolver: PrerequisiteResolver | None = None,
        validator: CatalogValidator | None = None,
        estimator: TimeEstimator | None = None,
        ai_client: MilestoneWriter | None = None,
    ):
        self.resolver = resolver or PrerequisiteResolver()
        self.validator = validator or CatalogValidator()
        self.estimator = estimator or TimeEstimator()
        self.ai_client = ai_client

    async def build_roadmap(
        self,
        goal_id: UUID,
        role_title_fa: str,
        role_title_en: str,
        skill_gaps: list[Any],
        user_capacity: WeeklyCapacity,
        generation_mode: str = "full",
        include_projects: bool = True,
        preferred_language: str = "fa",
    ) -> SynthesizedRoadmap:
        """
        Build a complete learning roadmap deterministically.

        Args:
            goal_id: UUID of career goal
            role_title_fa: Persian role title
            role_title_en: English role title
            skill_gaps: List of prioritized skill gap objects
            user_capacity: User weekly study hours and capacity
            generation_mode: "full" or "simple"
            include_projects: Whether to attach practice projects
            preferred_language: "fa" or "en"
        """
        # Step 1: Sort skill gaps topologically according to prerequisites
        ordered_skills = self.resolver.topological_sort(skill_gaps)

        # Step 2: Calculate completion time estimate
        time_estimate = await self.estimator.estimate_completion_time(
            skill_gaps=ordered_skills,
            user_capacity=user_capacity,
            include_buffer=True
        )

        # Step 3: Group ordered skills into milestones
        milestones = await self._synthesize_milestones(
            ordered_skills=ordered_skills,
            include_projects=include_projects,
            preferred_language=preferred_language,
            generation_mode=generation_mode,
        )

        # Step 4: Calculate total hours and summary statistics
        total_hours_min = sum(m.estimated_hours_min for m in milestones)
        total_hours_max = sum(m.estimated_hours_max for m in milestones)

        summary = {
            "total_milestones": len(milestones),
            "total_skills": len(skill_gaps),
            "total_practice_projects": sum(1 for m in milestones if m.practice_project is not None),
            "estimated_total_hours_min": total_hours_min,
            "estimated_total_hours_max": total_hours_max,
            "critical_path_weeks": time_estimate.critical_path_weeks,
        }

        title = f"نقشهٔ راه {role_title_fa}" if preferred_language == "fa" else f"Learning Path to {role_title_en}"
        description = (
            f"{len(milestones)} گام، حدود {time_estimate.weeks_min} تا {time_estimate.weeks_max} هفته."
            if preferred_language == "fa"
            else f"Personalized learning path with {len(milestones)} milestones, estimated in {time_estimate.weeks_min}-{time_estimate.weeks_max} weeks."
        )

        return SynthesizedRoadmap(
            id=uuid4(),
            goal_id=goal_id,
            title=title,
            description=description,
            generation_mode=generation_mode,
            estimated_weeks_min=time_estimate.weeks_min,
            estimated_weeks_max=time_estimate.weeks_max,
            milestones=milestones,
            summary_statistics=summary
        )

    async def _synthesize_milestones(
        self,
        ordered_skills: list[Any],
        include_projects: bool,
        preferred_language: str,
        generation_mode: str = "full",
    ) -> list[SynthesizedMilestone]:
        """Synthesize sequenced milestones from topologically ordered skills."""
        if not ordered_skills:
            return []

        milestones: list[SynthesizedMilestone] = []
        current_batch: list[Any] = []
        current_hours = 0
        sequence_order = 0
        milestone_of_skill: dict[UUID, UUID] = {}

        for skill in ordered_skills:
            skill_hours = getattr(skill, 'estimated_hours', 30)

            # Check if adding this skill exceeds max hours or max skills
            if current_batch and (
                current_hours + skill_hours > self.MAX_HOURS_PER_MILESTONE
                or len(current_batch) >= self.MAX_SKILLS_PER_MILESTONE
            ):
                # Finalize milestone for current batch
                milestone = await self._create_milestone(
                    skills=current_batch,
                    sequence_order=sequence_order,
                    prerequisite_ids=self._prerequisite_milestones(current_batch, milestone_of_skill),
                    include_project=include_projects,
                    preferred_language=preferred_language,
                    generation_mode=generation_mode,
                )
                milestones.append(milestone)
                milestone_of_skill.update({s.id: milestone.id for s in current_batch})
                sequence_order += 1
                current_batch = []
                current_hours = 0

            current_batch.append(skill)
            current_hours += skill_hours

        # Finalize last batch
        if current_batch:
            milestone = await self._create_milestone(
                skills=current_batch,
                sequence_order=sequence_order,
                prerequisite_ids=self._prerequisite_milestones(current_batch, milestone_of_skill),
                include_project=include_projects,
                preferred_language=preferred_language,
                generation_mode=generation_mode,
            )
            milestones.append(milestone)

        return milestones

    @staticmethod
    def _prerequisite_milestones(
        skills: list[Any], milestone_of_skill: dict[UUID, UUID]
    ) -> list[UUID]:
        """Earlier milestones that teach a prerequisite of these skills. Nothing else is locked."""
        needed = [
            milestone_of_skill[prerequisite]
            for skill in skills
            for prerequisite in getattr(skill, "prerequisites", [])
            if prerequisite in milestone_of_skill
        ]
        return list(dict.fromkeys(needed))

    async def _create_milestone(
        self,
        skills: list[Any],
        sequence_order: int,
        prerequisite_ids: list[UUID],
        include_project: bool,
        preferred_language: str,
        generation_mode: str = "full",
    ) -> SynthesizedMilestone:
        """Create a single synthesized milestone from a batch of skills."""
        milestone_id = uuid4()
        skill_ids = [skill.id for skill in skills]

        # Names
        skill_names_fa = [getattr(skill, 'skill_name_fa', getattr(skill, 'name', 'مهارت')) for skill in skills]
        skill_names_en = [getattr(skill, 'skill_name_en', getattr(skill, 'name', 'Skill')) for skill in skills]

        title = f"یادگیری {'، '.join(skill_names_fa)}" if preferred_language == "fa" else f"Mastering {', '.join(skill_names_en)}"
        description = (
            f"در این گام {' و '.join(skill_names_fa)} را با تمرین و کار واقعی یاد می‌گیرید."
            if preferred_language == "fa"
            else f"In this step, you will acquire practical proficiency in {' and '.join(skill_names_en)}."
        )

        # In full mode the writer may replace the wording; without its answer the built-in wording stays
        if generation_mode == "full" and self.ai_client:
            ai_data = await self.ai_client.synthesize_milestone(
                skill_names_fa=skill_names_fa,
                skill_names_en=skill_names_en,
                sequence_order=sequence_order,
                preferred_language=preferred_language,
            )
            if ai_data:
                title = ai_data.get("title") or title
                description = ai_data.get("description") or description


        outcome_fa = f"می‌توانم از {' و '.join(skill_names_fa)} در یک پروژهٔ واقعی استفاده کنم."
        outcome_en = f"I can implement {' and '.join(skill_names_en)} concepts in real-world projects."

        # Hours calculation (range)
        base_hours = sum(getattr(s, 'estimated_hours', 30) for s in skills)
        hours_min = int(base_hours * 0.9)
        hours_max = int(base_hours * 1.3)

        # Collect validated resources from closed catalog
        resources: list[dict[str, Any]] = []
        for skill in skills:
            preferred = await self.validator.get_preferred_resources(
                skill_id=skill.id,
                prefer_language=preferred_language,
                max_results=2
            )
            for res in preferred:
                if all(r["resource_id"] != str(res.id) for r in resources):
                    resources.append(self.validator.create_resource_reference(res))

        # Build practice project if requested
        project: PracticeProjectSpec | None = None
        if include_project:
            project = self._create_practice_project(
                skills=skills,
                preferred_language=preferred_language
            )

        target_level = max((getattr(s, 'required_level', 2) for s in skills), default=2)

        return SynthesizedMilestone(
            id=milestone_id,
            title=title,
            description=description,
            outcome_statement_fa=outcome_fa,
            outcome_statement_en=outcome_en,
            sequence_order=sequence_order,
            prerequisite_milestone_ids=prerequisite_ids,
            skill_ids=skill_ids,
            target_skill_level=target_level,
            estimated_hours_min=hours_min,
            estimated_hours_max=hours_max,
            learning_resources=resources,
            practice_project=project
        )

    def _create_practice_project(
        self,
        skills: list[Any],
        preferred_language: str
    ) -> PracticeProjectSpec:
        """Create a portfolio-ready practice project specification."""
        skill_names_fa = [getattr(skill, 'skill_name_fa', getattr(skill, 'name', 'مهارت')) for skill in skills]
        skill_names_en = [getattr(skill, 'skill_name_en', getattr(skill, 'name', 'Skill')) for skill in skills]

        title = f"پروژهٔ تمرینی: {skill_names_fa[0]}" if preferred_language == "fa" else f"Practice project: {skill_names_en[0]}"
        brief = (
            f"با {' و '.join(skill_names_fa)} یک نمونه‌کار بسازید."
            if preferred_language == "fa"
            else f"Build a standalone portfolio project using {' and '.join(skill_names_en)}."
        )

        deliverables = [
            {"id": "d1", "item": "طرح اولیه و بخش‌های پروژه" if preferred_language == "fa" else "Project structure setup", "completed": False},
            {"id": "d2", "item": "انجام بخش اصلی کار" if preferred_language == "fa" else "Finish the core of the work", "completed": False},
            {"id": "d3", "item": "گذاشتن نمونه‌کار در جایی که دیگران ببینند، با توضیح روشن" if preferred_language == "fa" else "Publish the work sample with a clear write-up", "completed": False},
        ]

        return PracticeProjectSpec(
            id=uuid4(),
            title=title,
            brief=brief,
            detailed_requirements=(
                "کار را به بخش‌های کوچک تقسیم کنید، تصمیم‌ها را توضیح دهید و نتیجه را طوری نشان دهید که دیگران بتوانند بررسی‌اش کنند."
                if preferred_language == "fa"
                else "Split the work into small parts, explain your decisions and present the result so someone else can check it."
            ),
            difficulty_level=2,
            estimated_hours=15,
            reinforced_skill_ids=[skill.id for skill in skills],
            deliverables=deliverables,
            example_projects=[]
        )
