"""Roadmaps: generation as a stored job, activation, editing and milestone completion.

A generated roadmap is a draft. Only the person activates it or completes a milestone; an agent cannot.
"""

import asyncio
import logging
import math
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from planner.engine.catalog_validator import CatalogValidator
from planner.engine.gap_calculator import PrioritizedGap
from planner.engine.roadmap_builder import RoadmapBuilder, SynthesizedMilestone, SynthesizedRoadmap
from planner.engine.time_estimator import PlanInfeasibleError, WeeklyCapacity
from sqlalchemy import and_, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.database import session_scope
from masir_api.errors import Problem, not_found
from masir_api.models import (
    Goal,
    Milestone,
    PracticeProject,
    ProjectEvidence,
    Roadmap,
    RoadmapJob,
    SkillEvidence,
    WeeklyPlan,
    WeeklyTask,
)
from masir_api.schemas.roadmap import (
    JobStatusResponse,
    MilestoneResponse,
    MilestoneSwapRequest,
    MilestoneUpdate,
    PrerequisiteValidationResponse,
    ProjectWork,
    RoadmapCreateRequest,
    RoadmapGenerationOptions,
    RoadmapResponse,
    RoadmapSummary,
)
from masir_api.services.ai_writer import CoreWriter
from masir_api.services.catalog import Catalog
from masir_api.services.goal_service import prerequisites, prioritized_gaps
from masir_api.services.outbox import announce
from masir_api.services.quota_service import Plan, consume, give_back, lock_person
from masir_api.services.readiness_service import owned_goal, recompute

logger = logging.getLogger(__name__)

STALE = timedelta(minutes=5)
MAX_ATTEMPTS = 3
WORDING_SECONDS = 150  # total wall time for all wording attempts, shorter than STALE
OPEN = ("not_started", "in_progress")
JOB_MESSAGES = {
    "queued": "Roadmap generation queued",
    "running": "Roadmap generation in progress",
    "completed": "The draft roadmap is ready to review",
    "failed": "Roadmap generation failed",
    "cancelled": "Roadmap generation was stopped",
}
JOB_ERRORS = {
    "plan-infeasible": "The plan does not fit in the allowed number of weeks. Reduce the scope or add weekly hours.",
    "no-skill-gaps": "Every required skill is already covered.",
    "goal-not-found": "The goal was removed.",
    "planner-unavailable": "The planner is unavailable, please try again shortly.",
}


@dataclass(slots=True)
class PlannedSkill:
    """A gap in the shape the planner reads."""

    id: UUID
    skill_name_fa: str
    skill_name_en: str
    estimated_hours: int
    required_level: int
    priority_score: float
    prerequisites: list[UUID]
    prerequisite_level: int = 0

    @property
    def name(self) -> str:
        return self.skill_name_en


# ---------------------------------------------------------------- generation


async def request_roadmap(
    session: AsyncSession, user_id: str, request: RoadmapCreateRequest, plan: Plan
) -> RoadmapJob:
    """Queue a roadmap. While one is being generated for the goal, that job is returned again."""
    goal = await owned_goal(session, request.goal_id, user_id)
    if goal.status != "active":
        raise Problem(409, "goal-not-active", "Resume the goal before planning it")
    await lock_person(session, user_id)
    running = await session.scalar(
        select(RoadmapJob).where(RoadmapJob.goal_id == goal.id, RoadmapJob.status.in_(["queued", "running"])).limit(1)
    )
    if running:
        return running
    essential, bonus = await prioritized_gaps(session, user_id, goal.role.skill_requirements)
    if not essential and not bonus:
        raise Problem(409, "no-skill-gaps", JOB_ERRORS["no-skill-gaps"])
    earlier = await session.scalar(select(func.count(Roadmap.id)).where(Roadmap.goal_id == goal.id))
    cap = plan.cap("roadmap_reviews")
    if earlier and not await consume(session, user_id, "roadmap_reviews", cap):
        raise Problem(403, "replan-quota-exceeded", f"The plan allows {cap} roadmap reviews a month", limit=cap)
    job = RoadmapJob(
        id=uuid4(),
        user_id=user_id,
        goal_id=goal.id,
        mode=request.mode,
        options=request.options.model_dump(mode="json"),
        org_id=plan.org_id,
        status="queued",
        attempts=0,
    )
    session.add(job)
    await session.flush()
    return job


async def owned_job(session: AsyncSession, job_id: UUID, user_id: str) -> RoadmapJob:
    job = await session.scalar(select(RoadmapJob).where(RoadmapJob.id == job_id, RoadmapJob.user_id == user_id))
    if job is None:
        raise not_found("job")
    return job


def job_response(job: RoadmapJob) -> JobStatusResponse:
    finished = job.status in {"completed", "failed", "cancelled"}
    return JobStatusResponse(
        job_id=job.id,
        status="in_progress" if job.status == "running" else job.status,
        progress_percentage=100.0 if job.status == "completed" else float(job.progress),
        message=JOB_MESSAGES[job.status],
        created_at=job.created_at,
        updated_at=job.updated_at,
        completed_at=job.updated_at if finished else None,
        result_id=job.roadmap_id,
        ai_answered=job.ai_answered,
        error_code=job.error_code,
        error_details=JOB_ERRORS.get(job.error_code or ""),
    )


async def cancel_job(session: AsyncSession, job_id: UUID, user_id: str) -> RoadmapJob:
    """Stop a roadmap that is being made. Nothing is stored, and a review it used is given back."""
    job = await session.scalar(
        select(RoadmapJob).where(RoadmapJob.id == job_id, RoadmapJob.user_id == user_id).with_for_update()
    )
    if job is None:
        raise not_found("job")
    if job.status in {"queued", "running"}:
        job.status = "cancelled"
        if await session.scalar(select(func.count(Roadmap.id)).where(Roadmap.goal_id == job.goal_id)):
            await give_back(session, user_id, "roadmap_reviews")
        await session.flush()
    return job


async def claim(job_id: UUID | None = None) -> UUID | None:
    """Take one waiting job, or one whose worker died. Two workers never get the same one."""
    async with session_scope() as session:
        waiting = or_(
            RoadmapJob.status == "queued",
            and_(RoadmapJob.status == "running", RoadmapJob.claimed_at < datetime.now(UTC) - STALE),
        )
        query = select(RoadmapJob).where(waiting).order_by(RoadmapJob.created_at).limit(1)
        if job_id:
            query = query.where(RoadmapJob.id == job_id)
        job = await session.scalar(query.with_for_update(skip_locked=True))
        if job is None:
            return None
        job.attempts += 1
        if job.attempts > MAX_ATTEMPTS:
            job.status, job.error_code = "failed", "planner-unavailable"
            await session.commit()
            return None
        job.status, job.claimed_at = "running", datetime.now(UTC)
        await session.commit()
        return job.id


async def run_job(job_id: UUID | None = None) -> bool:
    """Generate one roadmap. ``False`` when there was nothing to do."""
    claimed = await claim(job_id)
    if claimed is None:
        return False
    error: str | None = None
    try:
        await _generate(claimed)
    except PlanInfeasibleError:
        error = "plan-infeasible"
    except Problem as exc:
        error = exc.slug
    except Exception:
        logger.exception("roadmap job %s failed", claimed)
        async with session_scope() as session:  # another attempt, until ``claim`` gives up
            await _advance(session, claimed, status="queued")
            await session.commit()
        return True
    if error:
        async with session_scope() as session:
            await _advance(session, claimed, status="failed", error_code=error)
            await session.commit()
    return True


def _depths(needs: dict[UUID, list[UUID]]) -> dict[UUID, int]:
    depth: dict[UUID, int] = {}

    def visit(skill_id: UUID, path: frozenset[UUID]) -> int:
        if skill_id not in depth:
            before = [p for p in needs.get(skill_id, []) if p not in path]
            depth[skill_id] = max((visit(p, path | {skill_id}) + 1 for p in before), default=0)
        return depth[skill_id]

    for skill_id in needs:
        visit(skill_id, frozenset({skill_id}))
    return depth


async def _advance(session: AsyncSession, job_id: UUID, **values: Any) -> bool:
    """Change a job that still runs. ``False`` when the person stopped it."""
    changed = await session.execute(
        update(RoadmapJob)
        .where(RoadmapJob.id == job_id, RoadmapJob.status == "running")
        .values(**values)
        .returning(RoadmapJob.id)
        .execution_options(synchronize_session=False)
    )
    return changed.first() is not None


class _Asked:
    """Notes which milestones want wording. The model is asked later, when no database connection is held."""

    def __init__(self) -> None:
        self.milestones: list[dict[str, Any]] = []

    async def synthesize_milestone(self, **milestone: Any) -> None:
        self.milestones.append(milestone)


async def _plan(session: AsyncSession, job: RoadmapJob, asked: _Asked) -> tuple[SynthesizedRoadmap, list[PrioritizedGap]]:
    goal = await owned_goal(session, job.goal_id, job.user_id)
    options = RoadmapGenerationOptions.model_validate(job.options)
    essential, bonus = await prioritized_gaps(session, job.user_id, goal.role.skill_requirements)
    gaps = essential or bonus  # the roadmap closes what the role requires; bonus skills only when nothing else is left
    if not gaps:
        raise Problem(409, "no-skill-gaps", JOB_ERRORS["no-skill-gaps"])
    focus = set(options.focus_skill_ids)
    gaps = sorted(gaps, key=lambda gap: gap.skill_id not in focus)
    needs = await prerequisites(session, [gap.skill_id for gap in gaps])
    depth = _depths(needs)
    language = options.language_preference
    plan = await RoadmapBuilder(validator=CatalogValidator(Catalog(session, language)), ai_client=asked).build_roadmap(
        goal_id=goal.id,
        role_title_fa=goal.role.title_fa,
        role_title_en=goal.role.title_en,
        skill_gaps=[
            PlannedSkill(
                id=gap.skill_id,
                skill_name_fa=gap.skill_name_fa,
                skill_name_en=gap.skill_name_en,
                estimated_hours=gap.estimated_hours,
                required_level=gap.required_level,
                priority_score=gap.priority_score,
                prerequisites=needs.get(gap.skill_id, []),
                prerequisite_level=depth.get(gap.skill_id, 0),
            )
            for gap in gaps
        ],
        user_capacity=WeeklyCapacity(weekly_hours=goal.weekly_hours),
        generation_mode=job.mode,
        include_projects=options.include_practice_projects,
        preferred_language=language,
    )
    if plan.estimated_weeks_max > options.max_weeks:
        raise Problem(422, "plan-infeasible", JOB_ERRORS["plan-infeasible"])
    return plan, essential or bonus


async def _generate(job_id: UUID) -> None:
    asked = _Asked()
    async with session_scope() as session:
        job = await session.get_one(RoadmapJob, job_id)
        plan, gaps = await _plan(session, job, asked)

    writer = CoreWriter(job.org_id)
    until = time.monotonic() + WORDING_SECONDS
    # The badge describes the whole draft. Keep all planner text until every answer is ready.
    wording: list[dict[str, str]] = []
    for done, wanted in enumerate(asked.milestones, start=1):
        remaining = until - time.monotonic()
        if remaining <= 0:
            break
        try:
            async with asyncio.timeout(remaining):
                words = await writer.synthesize_milestone(**wanted)
        except TimeoutError:
            break
        if words is None:
            break
        wording.append(words)
        async with session_scope() as session:
            share = round(90 * done / len(asked.milestones))
            going = await _advance(session, job_id, progress=share, claimed_at=datetime.now(UTC))  # still at work
            await session.commit()
        if not going:
            return

    async with session_scope() as session:
        goal = await owned_goal(session, job.goal_id, job.user_id)
        complete = bool(wording) and len(wording) == len(asked.milestones) == len(plan.milestones)
        worded = complete if job.mode == "full" else None
        if worded:
            for milestone, words in zip(plan.milestones, wording, strict=True):
                milestone.title, milestone.description = words["title"], words["description"]
        # taken before the roadmap is written, so that a job stopped just now leaves nothing behind
        if not await _advance(session, job_id, status="completed", ai_answered=worded):
            return
        roadmap_id = await _store(session, goal, plan, "full" if worded else "simple", gaps)
        await session.execute(update(RoadmapJob).where(RoadmapJob.id == job_id).values(roadmap_id=roadmap_id))
        await session.commit()


async def _store(
    session: AsyncSession, goal: Goal, plan: SynthesizedRoadmap, mode: str, gaps: list[PrioritizedGap]
) -> UUID:
    previous = await session.scalar(
        select(Roadmap).where(Roadmap.goal_id == goal.id).order_by(Roadmap.version.desc()).limit(1)
    )
    roadmap = Roadmap(
        id=plan.id,
        user_id=goal.user_id,
        goal_id=goal.id,
        title=plan.title[:200],
        description=plan.description,
        generation_mode=mode,
        status="draft",
        estimated_weeks_min=plan.estimated_weeks_min,
        estimated_weeks_max=plan.estimated_weeks_max,
        version=previous.version + 1 if previous else 1,
        parent_roadmap_id=previous.id if previous else None,
        generated_by="masir-planner",
        milestones=[_milestone(m) for m in plan.milestones],
    )
    session.add(roadmap)
    await session.flush()
    announce(
        session,
        "masir.roadmap.created",
        key=str(roadmap.id),
        user_id=goal.user_id,
        data={
            "roadmap_id": str(roadmap.id),
            "goal_id": str(goal.id),
            "role_id": str(goal.role_id),
            "level": goal.role.level,
            "top_gap_skill_ids": [str(gap.skill_id) for gap in gaps[:5]],
        },
    )
    return roadmap.id


def _milestone(plan: SynthesizedMilestone) -> Milestone:
    project = plan.practice_project
    return Milestone(
        id=plan.id,
        title=plan.title[:200],
        description=plan.description,
        outcome_statement_fa=plan.outcome_statement_fa,
        outcome_statement_en=plan.outcome_statement_en,
        sequence_order=plan.sequence_order,
        prerequisite_milestone_ids=[str(i) for i in plan.prerequisite_milestone_ids],
        skill_ids=[str(i) for i in plan.skill_ids],
        target_skill_level=plan.target_skill_level,
        estimated_hours_min=plan.estimated_hours_min,
        estimated_hours_max=plan.estimated_hours_max,
        learning_resources=plan.learning_resources,
        status="not_started",
        practice_projects=[
            PracticeProject(
                title=project.title[:200],
                brief=project.brief,
                detailed_requirements=project.detailed_requirements,
                difficulty_level=project.difficulty_level,
                estimated_hours=project.estimated_hours,
                reinforced_skill_ids=[str(i) for i in project.reinforced_skill_ids],
                deliverables=project.deliverables,
                example_projects=[],
                status="not_started",
            )
        ]
        if project
        else [],
    )


# ---------------------------------------------------------------- reading


async def owned_roadmap(
    session: AsyncSession, roadmap_id: UUID, user_id: str, *, lock: bool = False
) -> Roadmap:
    query = (
        select(Roadmap)
        .where(Roadmap.id == roadmap_id, Roadmap.user_id == user_id)
        .options(selectinload(Roadmap.milestones).selectinload(Milestone.practice_projects))
    )
    roadmap = await session.scalar(query.with_for_update(of=Roadmap) if lock else query)
    if roadmap is None:
        raise not_found("roadmap")
    return roadmap


async def list_roadmaps(session: AsyncSession, user_id: str, goal_id: UUID | None) -> list[Roadmap]:
    query = select(Roadmap).where(Roadmap.user_id == user_id).order_by(Roadmap.created_at.desc()).limit(500)
    if goal_id:
        query = query.where(Roadmap.goal_id == goal_id)
    rows = await session.scalars(
        query.options(selectinload(Roadmap.milestones).selectinload(Milestone.practice_projects))
    )
    return list(rows.all())


def roadmap_response(roadmap: Roadmap) -> RoadmapResponse:
    milestones = sorted(roadmap.milestones, key=lambda m: m.sequence_order)
    fields: dict[str, Any] = {
        name: getattr(roadmap, name) for name in RoadmapResponse.model_fields if name not in {"summary", "milestones"}
    }
    return RoadmapResponse(
        **fields,
        summary=RoadmapSummary(
            total_milestones=len(milestones),
            total_skills=len({skill for m in milestones for skill in m.skill_ids}),
            total_practice_projects=sum(len(m.practice_projects) for m in milestones),
            estimated_total_hours_min=sum(m.estimated_hours_min for m in milestones),
            estimated_total_hours_max=sum(m.estimated_hours_max for m in milestones),
            completion_percentage=roadmap.completion_percentage,
        ),
        milestones=[MilestoneResponse.model_validate(m) for m in milestones],
    )


# ---------------------------------------------------------------- changes


async def activate(session: AsyncSession, roadmap_id: UUID, user_id: str) -> Roadmap:
    """Follow this roadmap. An earlier one of the same goal is archived; what was done in it stays done."""
    await lock_person(session, user_id)
    roadmap = await owned_roadmap(session, roadmap_id, user_id, lock=True)
    if roadmap.status == "active":
        return roadmap
    if roadmap.status != "draft":
        raise Problem(409, "roadmap-not-draft", "Only a draft roadmap can be activated")
    now = datetime.now(UTC)
    await session.execute(
        update(Roadmap)
        .where(Roadmap.goal_id == roadmap.goal_id, Roadmap.id != roadmap.id, Roadmap.status.in_(["active", "draft"]))
        .values(status="abandoned", updated_at=now)
        .execution_options(synchronize_session=False)
    )
    # unfinished tasks of the archived roadmap make room for this one's
    await session.execute(
        delete(WeeklyTask)
        .where(
            WeeklyTask.status == "pending",
            WeeklyTask.is_own.is_(False),
            WeeklyTask.weekly_plan_id.in_(
                select(WeeklyPlan.id).where(WeeklyPlan.goal_id == roadmap.goal_id, WeeklyPlan.end_date >= date.today())
            ),
        )
        .execution_options(synchronize_session=False)
    )
    roadmap.status, roadmap.started_at = "active", now
    _recount(roadmap, now)
    await session.flush()
    return roadmap


def _recount(roadmap: Roadmap, now: datetime) -> None:
    """Percentages and the current milestone, from what is really completed."""
    milestones = sorted(roadmap.milestones, key=lambda m: m.sequence_order)
    counted = [m for m in milestones if m.status != "skipped"]
    done = sum(m.status == "completed" for m in counted)
    roadmap.completion_percentage = round(done / len(counted) * 100, 1) if counted else 0.0
    if roadmap.status not in {"active", "completed"}:
        return
    finished = bool(counted) and done == len(counted)
    roadmap.status = "completed" if finished else "active"
    roadmap.completed_at = now if finished else None
    if not finished and not any(m.status == "in_progress" for m in milestones):
        following = next((m for m in milestones if m.status == "not_started"), None)
        if following:
            following.status, following.started_at = "in_progress", now


def _find(roadmap: Roadmap, milestone_id: UUID) -> Milestone:
    milestone = next((m for m in roadmap.milestones if m.id == milestone_id), None)
    if milestone is None:
        raise not_found("milestone")
    return milestone


async def save_project(session: AsyncSession, project_id: UUID, user_id: str, work: ProjectWork) -> PracticeProject:
    project = await session.scalar(
        select(PracticeProject)
        .join(Milestone)
        .join(Roadmap)
        .where(PracticeProject.id == project_id, Roadmap.user_id == user_id)
        .options(selectinload(PracticeProject.milestone).selectinload(Milestone.roadmap))
    )
    if project is None:
        raise not_found("project")
    if project.milestone.roadmap.status != "active" or project.milestone.status == "completed":
        raise Problem(409, "milestone-closed", "The milestone of this project is not open")
    if unknown := set(work.done) - {str(step["id"]) for step in project.deliverables}:
        raise Problem(422, "unknown-step", "The project has no such step", steps=sorted(unknown))
    project.deliverables = [{**step, "completed": str(step["id"]) in work.done} for step in project.deliverables]
    project.self_check = {str(name): value for name, value in work.self_check.items()}
    project.result_url = str(work.result_url) if work.result_url else None
    if work.done or project.result_url or any(work.self_check.values()):
        project.status, project.started_at = "in_progress", project.started_at or datetime.now(UTC)
    else:
        project.status, project.started_at = "not_started", None
    await session.flush()
    return project


async def complete_milestone(
    session: AsyncSession, roadmap_id: UUID, milestone_id: UUID, user_id: str, project_url: str | None = None
) -> Milestone:
    """The person says the milestone is done. It counts for readiness as their own claim, with a link or without."""
    roadmap = await owned_roadmap(session, roadmap_id, user_id, lock=True)
    milestone = _find(roadmap, milestone_id)
    if roadmap.status not in {"active", "completed"}:
        raise Problem(409, "roadmap-not-active", "Activate the roadmap first")
    if milestone.status == "completed":
        return milestone
    done = {str(m.id) for m in roadmap.milestones if m.status in {"completed", "skipped"}}
    if missing := [i for i in milestone.prerequisite_milestone_ids if i not in done]:
        raise Problem(409, "prerequisite-violation", "Complete the prerequisite milestones first", violations=missing)
    now = datetime.now(UTC)
    milestone.status, milestone.completion_percentage, milestone.completed_at = "completed", 100.0, now
    goal = await owned_goal(session, roadmap.goal_id, user_id)
    required = {str(r.skill_id): r.min_level for r in goal.role.skill_requirements}
    for skill_id in milestone.skill_ids:
        await session.execute(
            insert(SkillEvidence)
            .values(
                user_id=user_id,
                source="milestone",
                ref_id=str(milestone.id),
                skill_id=UUID(skill_id),
                level=required.get(skill_id, milestone.target_skill_level),
                details={"project_url": project_url} if project_url else {},
            )
            .on_conflict_do_nothing()
        )
    if project_url and milestone.practice_projects:
        project = milestone.practice_projects[0]
        project.status, project.completed_at = "completed", now
        await session.execute(
            insert(ProjectEvidence)
            .values(
                practice_project_id=project.id,
                user_id=user_id,
                title=project.title,
                description=project.brief,
                portfolio_url=project_url,
                evidence_type="portfolio",
            )
            .on_conflict_do_update(
                constraint="uq_project_evidence_user_project", set_={"portfolio_url": project_url, "updated_at": now}
            )
        )
    _recount(roadmap, now)
    announce(
        session,
        "masir.milestone.completed",
        key=str(roadmap.id),
        user_id=user_id,
        data={
            "roadmap_id": str(roadmap.id),
            "milestone_id": str(milestone.id),
            "skill_ids": milestone.skill_ids,
            "evidence_type": "project_link" if project_url else "self_check",
        },
    )
    await recompute(session, user_id)
    return milestone


async def update_milestone(
    session: AsyncSession, roadmap_id: UUID, milestone_id: UUID, user_id: str, change: MilestoneUpdate
) -> Milestone:
    roadmap = await owned_roadmap(session, roadmap_id, user_id, lock=True)
    milestone = _find(roadmap, milestone_id)
    changes = change.model_dump(exclude_unset=True, exclude_none=True)
    status = changes.pop("status", None)
    for field, value in changes.items():
        setattr(milestone, field, value)
    if milestone.estimated_hours_max < milestone.estimated_hours_min:
        raise Problem(422, "validation-error", "estimated_hours_max is below estimated_hours_min")
    if status == "completed":
        await session.flush()
        return await complete_milestone(session, roadmap_id, milestone_id, user_id)
    if status and status != milestone.status:
        if milestone.status == "completed":  # taking a completion back also takes its evidence back
            await session.execute(
                delete(SkillEvidence).where(
                    SkillEvidence.user_id == user_id,
                    SkillEvidence.source == "milestone",
                    SkillEvidence.ref_id == str(milestone.id),
                )
            )
        now = datetime.now(UTC)
        milestone.status, milestone.completion_percentage, milestone.completed_at = status, 0.0, None
        if status == "in_progress":
            milestone.started_at = milestone.started_at or now
            for other in roadmap.milestones:
                if other is not milestone and other.status == "in_progress":
                    other.status = "not_started"
        _recount(roadmap, now)
        await recompute(session, user_id)
    await session.flush()
    return milestone


async def swap_milestones(
    session: AsyncSession, roadmap_id: UUID, user_id: str, swap: MilestoneSwapRequest
) -> PrerequisiteValidationResponse:
    roadmap = await owned_roadmap(session, roadmap_id, user_id, lock=True)
    order = sorted(roadmap.milestones, key=lambda m: m.sequence_order)
    first, second = swap.from_sequence_order, swap.to_sequence_order
    if max(first, second) >= len(order):
        raise Problem(422, "validation-error", "There is no milestone at that position")
    order[first], order[second] = order[second], order[first]
    seen: set[str] = set()
    violations = []
    titles = {str(m.id): m.title for m in order}
    for milestone in order:
        violations += [
            f"'{milestone.title}' needs '{titles.get(needed, needed)}' first"
            for needed in milestone.prerequisite_milestone_ids
            if needed not in seen
        ]
        seen.add(str(milestone.id))
    if violations:
        raise Problem(
            409,
            "prerequisite-violation",
            "This order breaks a prerequisite",
            violations=violations,
            suggestions=["Keep foundational milestones ahead of advanced milestones"],
        )
    # positions are unique per roadmap, so step aside before taking the new ones
    for position in {first, second}:
        order[position].sequence_order += len(order)
    await session.flush()
    for position in {first, second}:
        order[position].sequence_order = position
    await session.flush()
    return PrerequisiteValidationResponse(valid=True)


async def push_back(session: AsyncSession, goal_id: UUID, lost_weeks: float) -> Roadmap | None:
    """Busy weeks move the estimate; they never remove progress."""
    roadmap = await session.scalar(
        select(Roadmap)
        .where(Roadmap.goal_id == goal_id, Roadmap.status == "active")
        .options(selectinload(Roadmap.milestones))
        .with_for_update(of=Roadmap)
    )
    if roadmap:
        extra = math.ceil(lost_weeks)
        roadmap.estimated_weeks_min = min(104, roadmap.estimated_weeks_min + extra)
        roadmap.estimated_weeks_max = min(104, roadmap.estimated_weeks_max + extra)
    return roadmap
