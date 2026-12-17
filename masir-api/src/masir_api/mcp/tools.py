"""Tools with custom queries or multiple steps. Each uses the same scope as its REST route.

None of them acts outside Masir. What an agent creates is a draft; changing the plan a person already follows asks
for their approval in Core first. Titles and addresses come from the catalogue only: a tool cannot add a link.
"""

import asyncio
import math
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.core_auth import Principal
from masir_api.core_client import CoreError
from masir_api.database import session_scope
from masir_api.errors import Problem, core_problem
from masir_api.mcp.money import Toman, check_price, in_words
from masir_api.mcp.parts import Part, page_of
from masir_api.mcp_auth import asked, caller, outward_gate
from masir_api.models import Goal, LearningResource, Roadmap, RoadmapJob, Role, WeeklyPlan
from masir_api.schemas.course import ExerciseLevel
from masir_api.schemas.goal import GoalCreateRequest
from masir_api.schemas.resource import LearningResourceResponse
from masir_api.schemas.roadmap import RoadmapCreateRequest, RoadmapGenerationOptions
from masir_api.schemas.weekly_plan import BusyPeriodCreateRequest, WeeklyTaskCompleteRequest
from masir_api.services import (
    busy_period_service,
    course_plan,
    exercise_service,
    goal_service,
    rate_limit,
    roadmap_service,
    weekly_service,
)
from masir_api.services.catalog import is_free
from masir_api.services.market_service import market_demand
from masir_api.services.normalizer import has_words, search_words
from masir_api.services.quota_service import plan_for
from masir_api.services.readiness_service import current_goal_id, current_roadmap, owned_goal
from masir_api.services.resource_service import ResourceService, Sort
from masir_api.services.role_service import RoleService
from masir_api.utils.jalali import get_jalali_week_info, get_week_saturday_and_friday, parse_jalali_week_code

SCOPES = {
    "search_records": "masir.goals:read",
    "create_career_plan": "masir.goals:write",
    "get_skill_gaps": "masir.goals:read",
    "get_next_steps": "masir.goals:read",
    "log_progress": "masir.goals:write",
    "get_market_demand": "masir.roles:read",
    "find_courses": "masir.roles:read",
    "compare_courses": "masir.roles:read",
    "find_exercises": "masir.roles:read",
    "add_course_to_plan": "masir.goals:write",
}
PLAN_WAIT_SECONDS = 15
NO_COURSE = (
    "No course of the catalogue has these words. Try once with other words at most, then say so. What the person "
    "already has in mind can be put in their library with add_library_item."
)
Level = Literal["intern", "junior", "mid", "senior"]
Week = Annotated[str, Field(description="Jalali week, for example 1405-W28")]

_generating: set[asyncio.Task[bool]] = set()


@asynccontextmanager
async def _acting(ctx: Context, tool: str) -> AsyncIterator[tuple[Principal, AsyncSession]]:
    who = await caller(ctx, SCOPES[tool])
    try:
        if SCOPES[tool].endswith(":write"):
            await rate_limit.allow("writes", who.sub, rate_limit.WRITES)
        if tool == "create_career_plan":
            await rate_limit.allow("roadmaps", who.sub, rate_limit.SLOW)
        async with session_scope() as session:
            yield who, session
    except Problem as exc:
        raise ToolError(f"{exc.slug}: {exc.detail}") from exc
    except CoreError as exc:
        problem = core_problem(exc)
        raise ToolError(f"{problem.slug}: {problem.detail}") from exc


def _parse_week(code: str | None) -> tuple[int, int]:
    if code is None:
        return get_jalali_week_info(date.today())[:2]
    try:
        year, week = parse_jalali_week_code(code)
    except ValueError as exc:
        raise Problem(422, "invalid-week", str(exc)) from exc
    weekly_service.week_bounds(year, week)
    return year, week


async def _plan_result(session: AsyncSession, goal: Goal, job: RoadmapJob | None) -> dict[str, Any]:
    if job is not None:
        await session.refresh(job)
        if job.status == "failed":
            code = job.error_code or "planner-unavailable"
            raise Problem(422, code, roadmap_service.JOB_ERRORS.get(code, code))
    roadmap = await session.get(Roadmap, job.roadmap_id) if job and job.roadmap_id else None
    if roadmap is None and job is None:
        roadmap = await session.scalar(
            select(Roadmap).where(Roadmap.goal_id == goal.id).order_by(Roadmap.version.desc()).limit(1)
        )
    gaps = await goal_service.goal_gaps(session, goal.id, goal.user_id)
    every_gap = [*gaps.essential_gaps, *gaps.bonus_gaps]
    web = os.environ.get("MASIR_WEB_URL", "http://localhost:3350").rstrip("/")
    return {
        "goal_id": str(goal.id),
        "roadmap_id": str(roadmap.id) if roadmap else None,
        "status": roadmap.status if roadmap else "generating",
        "est_weeks": {"min": roadmap.estimated_weeks_min, "max": roadmap.estimated_weeks_max} if roadmap else None,
        "top_gaps": [
            {"skill_id": str(g.skill_id), "name": g.skill_name_fa, "priority": round(g.priority_score, 2)}
            for g in every_gap[:5]
        ],
        "gaps_total": len(every_gap),  # get_skill_gaps has them all
        "review_url": f"{web}/roadmaps/{roadmap.id}" if roadmap else f"{web}/goals/{goal.id}",
    }


def register(server: MCPServer[Any]) -> None:
    @server.tool(name="search_records", description="Find my career goals by Persian or English role title.")
    async def search_records(
        ctx: Context,
        q: Annotated[str, Field(min_length=2, max_length=80)],
        limit: Annotated[int, Field(ge=1, le=20)] = 6,
        part: Annotated[int, Field(ge=1, le=100000, description="Result page, starting at 1. Keep the same limit.")] = 1,
    ) -> dict[str, Any]:
        async with _acting(ctx, "search_records") as (who, session):
            if not who.is_human and not who.assistant:
                raise ToolError("forbidden: private workspace search")
            if not search_words(q) or not any(c.isalnum() for c in q):
                return {"total": 0, "items": []}
            query = (
                select(Goal.id, Role.title_fa, Role.title_en)
                .join(Role, Role.id == Goal.role_id)
                .where(Goal.user_id == who.sub, has_words(q, Role.title_fa, Role.title_en))
            )
            total = await session.scalar(select(func.count()).select_from(query.subquery()))
            if not total:
                return {"total": 0, "items": []}
            rows = (await session.execute(
                query.order_by(Goal.updated_at.desc(), Goal.id).offset((part - 1) * limit).limit(limit)
            )).all()
            web = os.environ.get("MASIR_WEB_URL", "http://localhost:3350").rstrip("/")
            return {
                **page_of(part, limit, len(rows), total),
                "items": [
                    {
                        "id": str(row.id),
                        "kind": "goal",
                        "title": row.title_fa[:160],
                        "note": row.title_en[:160],
                        "url": f"{web}/goals/{row.id}",
                    }
                    for row in rows
                ],
            }

    @server.tool(
        name="create_career_plan",
        description=(
            "Set a target role for the person and draft a learning roadmap for it. The draft changes nothing "
            "until the person activates it in Masir. Calling it again for the same role returns the same draft."
        ),
    )
    async def create_career_plan(
        ctx: Context,
        role: Annotated[str, Field(min_length=2, max_length=200, description="Role id, slug or title")],
        level: Level = "junior",
        weekly_hours: Annotated[int, Field(description="Hours of study a week, 2 to 40")] = 10,
        start_date: Annotated[date | None, Field(description="Default: next Saturday")] = None,
        language: Annotated[Literal["fa", "en"], Field(description="Language of texts and preferred resources")] = "fa",
    ) -> dict[str, Any]:
        async with _acting(ctx, "create_career_plan") as (who, session):
            if not 2 <= weekly_hours <= 40:
                raise Problem(422, "invalid-time-budget", "weekly_hours must be between 2 and 40")
            saturday, _ = get_week_saturday_and_friday(date.today())
            start = start_date or saturday + timedelta(days=7)
            if start < date.today():
                raise Problem(422, "invalid-time-budget", "start_date is in the past")
            target = await RoleService(session).role_by_title(role, level)
            existing = await session.scalar(
                select(Goal.id)
                .where(Goal.user_id == who.sub, Goal.role_id == target.id, Goal.status == "active")
                .limit(1)
            )
            plan = await plan_for(who)
            if existing:
                goal = await owned_goal(session, existing, who.sub)
                if await session.scalar(
                    select(Roadmap.id).where(Roadmap.goal_id == goal.id, Roadmap.status != "abandoned").limit(1)
                ):
                    return await _plan_result(session, goal, None)
            else:
                request = GoalCreateRequest(role_id=target.id, weekly_hours=weekly_hours, start_date=start)
                goal = await goal_service.create_goal(session, who.sub, request, plan)
            options = RoadmapGenerationOptions(language_preference=language)
            job = await roadmap_service.request_roadmap(
                session, who.sub, RoadmapCreateRequest(goal_id=goal.id, options=options), plan
            )
            await session.commit()
            # the job is stored, so the worker finishes it if this process stops
            task = asyncio.create_task(roadmap_service.run_job(job.id))
            _generating.add(task)
            task.add_done_callback(_generating.discard)
            await asyncio.wait({task}, timeout=PLAN_WAIT_SECONDS)
            return await _plan_result(session, goal, job)

    @server.tool(
        name="get_skill_gaps",
        description="The skills the person still needs for their target role, most important first, with the reason.",
    )
    async def get_skill_gaps(
        ctx: Context,
        goal_id: Annotated[UUID | None, Field(description="Default: the latest active goal")] = None,
        limit: Annotated[int, Field(ge=1, le=20)] = 10,
        part: Part = 1,
    ) -> dict[str, Any]:
        async with _acting(ctx, "get_skill_gaps") as (who, session):
            goal = await owned_goal(session, await current_goal_id(session, who.sub, goal_id), who.sub)
            gaps = await goal_service.goal_gaps(session, goal.id, who.sub)
            every_gap = [*gaps.essential_gaps, *gaps.bonus_gaps]
            shown = every_gap[(part - 1) * limit : part * limit]
            market = await market_demand(session, goal.role)
            window = market.observation_window
            return {
                "goal_id": str(goal.id),
                "role": {"id": str(goal.role_id), "title": goal.role.title_fa, "level": goal.role.level},
                **page_of(part, limit, len(shown), len(every_gap)),
                "gaps": [
                    {
                        "skill_id": str(g.skill_id),
                        "name": g.skill_name_fa,
                        "current_level": g.current_level,
                        "required_level": g.required_level,
                        "demand_share": g.market_demand,
                        "priority": round(g.priority_score, 2),
                        "essential": g.importance == "essential",
                        "reason": g.rationale_fa,
                    }
                    for g in shown
                ],
                "market": {
                    "sample_size": market.sample_size,
                    "window": {"start": window.start_date.isoformat(), "end": window.end_date.isoformat()},
                },
                "insufficient_data": market.insufficient_data,
            }

    @server.tool(
        name="get_next_steps",
        description="This week's tasks with their resources, the current milestone and the time spent so far.",
    )
    async def get_next_steps(
        ctx: Context, goal_id: UUID | None = None, week: Week | None = None
    ) -> dict[str, Any]:
        async with _acting(ctx, "get_next_steps") as (who, session):
            year, number = _parse_week(week)
            goal = await current_goal_id(session, who.sub, goal_id)
            plan = await weekly_service.weekly_plan(session, who.sub, goal, year, number)
            ids = [task.resource_id for task in plan.tasks if task.resource_id]
            rows = await session.scalars(select(LearningResource).where(LearningResource.id.in_(ids)))
            resources = {row.id: row for row in rows.all()}
            roadmap = await current_roadmap(session, goal)
            milestone = (
                next((m for m in roadmap.milestones if m.status in {"in_progress", "not_started"}), None)
                if roadmap
                else None
            )
            weekly_hours = (await owned_goal(session, goal, who.sub)).weekly_hours
            return {
                "week": f"{year}-W{number:02d}",
                "tasks": [
                    {
                        "task_id": str(task.id),
                        "title": task.title,
                        "type": "resource" if task.resource_id else "project",
                        "est_minutes": round(task.estimated_hours * 60),
                        "status": task.status,
                        "resource": _resource(resources.get(task.resource_id)) if task.resource_id else None,
                    }
                    for task in sorted(plan.tasks, key=lambda t: t.order_index)
                ],
                "next_milestone": {
                    "title": milestone.title,
                    "outcome": milestone.outcome_statement_fa,
                    "est_weeks": {
                        "min": math.ceil(milestone.estimated_hours_min / weekly_hours),
                        "max": math.ceil(milestone.estimated_hours_max / weekly_hours),
                    },
                }
                if milestone
                else None,
                "progress": _progress(plan),
                "note": None if roadmap else "No roadmap is active yet; the person activates a draft in Masir first.",
            }

    @server.tool(
        name="log_progress",
        description=(
            "Record what the person said about one task (done or skipped), or mark a week as busy so it gets "
            "lighter. Milestones cannot be completed here; the person does that in Masir."
        ),
    )
    async def log_progress(
        ctx: Context,
        status: Literal["done", "skipped", "busy_week"],
        task_id: Annotated[UUID | None, Field(description="For done and skipped")] = None,
        week: Annotated[Week | None, Field(description="For busy_week; default: this week")] = None,
        minutes: Annotated[int | None, Field(ge=1, le=6000, description="Time really spent on the task")] = None,
        note: Annotated[str | None, Field(max_length=500)] = None,
        capacity: Annotated[Literal[0, 25, 50], Field(description="Percent of normal time left in a busy week")] = 50,
        goal_id: Annotated[UUID | None, Field(description="For busy_week; default: the latest active goal")] = None,
    ) -> dict[str, Any]:
        async with _acting(ctx, "log_progress") as (who, session):
            if (status == "busy_week") == (task_id is not None):
                raise Problem(422, "validation-error", "Give task_id for done and skipped, and no task_id for busy_week")
            if task_id:
                task = await weekly_service.owned_task(session, task_id, who.sub)
                change = WeeklyTaskCompleteRequest(
                    status="completed" if status == "done" else "skipped", actual_minutes=minutes, note=note
                )
                await weekly_service.update_task(session, task, who.sub, change)
                plan, goal = task.weekly_plan, task.weekly_plan.goal_id
                await session.commit()
            else:
                year, number = _parse_week(week)
                goal = await current_goal_id(session, who.sub, goal_id)
                busy = BusyPeriodCreateRequest(capacity_percentage=capacity, reason="personal")
                await busy_period_service.mark_busy(session, who.sub, goal, year, number, busy)
                await session.commit()
                plan = await weekly_service.weekly_plan(session, who.sub, goal, year, number)
            review = await weekly_service.adaptive_review(session, await owned_goal(session, goal, who.sub))
            return {
                "updated": True,
                "week": f"{plan.week_year}-W{plan.week_number:02d}",
                "week_progress": _progress(plan),
                "replan_suggested": review.should_replan,
            }

    @server.tool(
        name="get_market_demand",
        description=(
            "How often real job postings on Resana ask for each skill of a role. Under 30 postings no share is "
            "given. The figures describe postings, not anyone's chance of being hired."
        ),
    )
    async def get_market_demand(
        ctx: Context,
        role: Annotated[str, Field(min_length=2, max_length=200, description="Role id, slug or title")],
        level: Level | None = None,
        region: Annotated[str | None, Field(max_length=100, description="A city; default: everywhere")] = None,
    ) -> dict[str, Any]:
        async with _acting(ctx, "get_market_demand") as (_, session):
            target = await RoleService(session).role_by_title(role, level)
            market = await market_demand(session, target, city=region)
            window = market.observation_window
            return {
                "role": {"id": str(market.role_id), "title": market.title_fa, "level": market.level},
                "region": region,
                "sample_size": market.sample_size,
                "window": {"start": window.start_date.isoformat(), "end": window.end_date.isoformat()},
                "skill_shares": [
                    {
                        "skill_id": str(d.skill_id) if d.skill_id else None,
                        "name": d.skill_name_fa,
                        "share": round(d.demand_percentage / 100, 3),
                        "essential": d.essential,
                    }
                    for d in market.skill_demands
                ],
                "insufficient_data": market.insufficient_data,
                "sources": ["Resana job postings"],
            }

    @server.tool(
        name="find_courses",
        description=(
            "Search the course catalogue (Maktabkhooneh, Quera, Microsoft Learn and others) by words or a skill. "
            "Every row has its site, address and the date it was read. Prices and hours are of that day; null means "
            "the site does not say it. Never add a course or an address that is not in the answer. Only courses are "
            "here: a book, a video or a course the person names themselves goes to their library with add_library_item."
        ),
    )
    async def find_courses(
        ctx: Context,
        query: Annotated[str, Field(min_length=2, max_length=120, description="Words of a title, a teacher or a skill")],
        language: Literal["fa", "en"] | None = None,
        free_only: bool = False,
        max_price_toman: Annotated[Toman, Field(ge=0)] = None,
        max_hours: Annotated[int | None, Field(ge=1, le=1000)] = None,
        sort: Sort = "best",
        limit: Annotated[int, Field(ge=1, le=20)] = 8,
        part: Part = 1,
    ) -> dict[str, Any]:
        async with _acting(ctx, "find_courses") as (_, session):
            if wrong := check_price(max_price_toman):
                raise Problem(422, "implausible-price", wrong)
            found, total = await ResourceService(session).list_resources(
                q=query,
                language=language,
                free_only=free_only,
                max_price=max_price_toman,
                max_hours=max_hours,
                sort=sort,
                page=part,
                page_size=limit,
            )
            limit_said = {"max_price": in_words(max_price_toman)} if max_price_toman else {}
            nothing = {} if total else {"note": NO_COURSE}
            said = page_of(part, limit, len(found), total)
            return {**said, **limit_said, **nothing, "courses": [_course(row) for row in found]}

    @server.tool(
        name="compare_courses",
        description="Two or three courses of the catalogue side by side, by the ids that find_courses gave.",
    )
    async def compare_courses(
        ctx: Context, course_ids: Annotated[list[UUID], Field(min_length=2, max_length=3)]
    ) -> dict[str, Any]:
        async with _acting(ctx, "compare_courses") as (_, session):
            web = os.environ.get("MASIR_WEB_URL", "http://localhost:3350").rstrip("/")
            rows = await ResourceService(session).compare(course_ids)
            return {
                "courses": [_course(row) for row in rows],
                "page": f"{web}/resources/compare?ids={','.join(str(row.id) for row in rows)}",
            }

    @server.tool(
        name="find_exercises",
        description="Practice exercises on their own sites, by topic words and level. Only name, level and address.",
    )
    async def find_exercises(
        ctx: Context,
        topic: Annotated[str | None, Field(max_length=60, description="python, database, linux, react, llm ...")] = None,
        query: Annotated[str | None, Field(max_length=120, description="Words of the name")] = None,
        level: ExerciseLevel | None = None,
        limit: Annotated[int, Field(ge=1, le=20)] = 8,
        part: Part = 1,
    ) -> dict[str, Any]:
        async with _acting(ctx, "find_exercises") as (_, session):
            found = await exercise_service.find(session, q=query, topic=topic, level=level, page=part, page_size=limit)
            return {
                **page_of(part, limit, len(found.exercises), found.total),
                "exercises": [row.model_dump(mode="json", exclude={"skill_ids"}) for row in found.exercises],
            }

    @server.tool(
        name="add_course_to_plan",
        description=(
            "Put a course of the catalogue into a step of the person's roadmap, or in the place of another course. "
            "An assistant needs the person's approval in Resana first."
        ),
    )
    async def add_course_to_plan(
        ctx: Context,
        course_id: UUID,
        milestone_id: Annotated[UUID | None, Field(description="Default: the step the person is working on")] = None,
        instead_of: Annotated[UUID | None, Field(description="The course it replaces")] = None,
        goal_id: Annotated[UUID | None, Field(description="Default: the latest active goal")] = None,
    ) -> dict[str, Any]:
        async with _acting(ctx, "add_course_to_plan") as (who, session):
            course = await ResourceService(session).get_resource_by_id(course_id)
            if milestone_id is None:
                roadmap = await current_roadmap(session, await current_goal_id(session, who.sub, goal_id))
                step = next((m for m in roadmap.milestones if m.status == "in_progress"), None) if roadmap else None
                if step is None:
                    raise Problem(409, "no-active-step", "No step of a roadmap is under way; the person starts one in Masir")
                milestone_id = step.id
            await exercise_service.owned_milestone(session, milestone_id, who.sub)
            waiting = await outward_gate(
                who,
                tool="add_course_to_plan",
                summary=f"Add the course: {course.title} ({course.provider_name})",
                payload=asked(ctx),
            )
            if waiting:
                return waiting
            milestone = await course_plan.choose(session, milestone_id, who.sub, course_id, instead_of)
            await session.commit()
            return {
                "status": "added",
                "milestone": {"id": str(milestone.id), "title": milestone.title},
                "courses": [item["title"] for item in milestone.learning_resources],
            }


def _price(free: bool, toman: int | None, usd: float | None) -> dict[str, Any]:
    return {"free": free, "toman": toman, "usd": usd, **({"in_words": in_words(toman)} if toman else {})}


def _course(row: LearningResourceResponse) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "title": row.title,
        "url": row.url,
        "site": row.provider_name,
        "read_on": row.last_checked.date().isoformat() if row.last_checked else None,
        "teacher": row.teacher,
        "language": row.language,
        "level": row.level,
        "minutes": row.duration_minutes or (row.duration_hours * 60 if row.duration_hours else None),
        "price": _price(row.is_free, row.price_toman, row.price_usd),
        "rating": {"mean": row.source_rating, "people": row.source_ratings_count} if row.source_rating else None,
        "opens_from_iran": row.access_label,
        "affiliate": row.is_affiliate,
        "status": row.status,
    }


def _resource(resource: LearningResource | None) -> dict[str, Any] | None:
    if resource is None:
        return None
    return {
        "title": resource.title,
        "url": resource.url,
        "price": _price(is_free(resource), resource.price_toman, resource.price_usd),
        "access_iran": resource.access_label,
        "affiliate": resource.is_affiliate,
        "status": resource.status,
    }


def _progress(plan: WeeklyPlan) -> dict[str, int]:
    return {"done_minutes": round(plan.completed_hours * 60), "planned_minutes": round(plan.target_hours * 60)}
