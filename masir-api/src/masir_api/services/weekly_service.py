"""Weekly plans: tasks come from the milestone the person is working on, never from a template."""

from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from masir_api.errors import Problem, not_found
from masir_api.models import BusyPeriod, Goal, LearningResource, Milestone, PlanChange, Roadmap, WeeklyPlan, WeeklyTask
from masir_api.schemas.weekly_plan import (
    AdaptiveReplanningSuggestionResponse,
    OwnTaskRequest,
    SuggestedBusyPeriod,
    WeeklyPlanResponse,
    WeeklyReflectionRequest,
    WeeklyTaskCompleteRequest,
    WeeklyTaskResponse,
)
from masir_api.services.anti_spam_service import AntiSpamService
from masir_api.services.library_service import owned_item
from masir_api.services.quota_service import lock_person
from masir_api.services.readiness_service import current_roadmap, owned_goal
from masir_api.utils.jalali import detect_occasion, get_jalali_week_bounds, get_jalali_week_info

PLAN_AHEAD = timedelta(weeks=8)
MAX_TASKS = 6
MAX_OWN_TASKS = 10
MAX_TASK_HOURS = 4.0
MIN_TASK_HOURS = 0.5
DONE = ("completed", "alternative")


def should_trigger_adaptive_replanning(
    recent_completion_rates: list[float],
    hard_reflection_count: int,
) -> tuple[bool, str | None]:
    """
    Check if adaptive replanning should be suggested.

    Triggers blamelessly when:
    1. Two consecutive weeks have < 50% completion rate (0.5), OR
    2. Three "hard" reflections are recorded.
    """
    # 1. Check for 2 consecutive weeks < 50%
    if len(recent_completion_rates) >= 2:
        for i in range(len(recent_completion_rates) - 1):
            if recent_completion_rates[i] < 0.5 and recent_completion_rates[i + 1] < 0.5:
                return (
                    True,
                    "دو هفتهٔ پشت سر هم کمتر از نصف برنامه را انجام دادید. بهتر است برنامه را با وقتی که دارید هماهنگ کنید."
                )

    # 2. Check for 3 hard reflections
    if hard_reflection_count >= 3:
        return (
            True,
            "سه بار گفتید هفته سخت بود. بهتر است کارهای هر هفته را کمتر کنید."
        )

    return False, None


def week_bounds(year: int, week: int) -> tuple[date, date]:
    """The Saturday and Friday of a Jalali week, or ``invalid-week``."""
    if 1300 <= year <= 1500 and 1 <= week <= 53:
        start, end = get_jalali_week_bounds(year, week)
        if get_jalali_week_info(start)[:2] == (year, week):
            return start, end
    raise Problem(422, "invalid-week", f"{year}-W{week:02d} is not a week of the Jalali calendar")


def plan_response(plan: WeeklyPlan) -> WeeklyPlanResponse:
    # Nowruz, Ramadan and exams are only suggested; the week changes when the person marks it busy
    occasion = detect_occasion(plan.start_date, plan.end_date) if plan.capacity_percentage == 100 else None
    return WeeklyPlanResponse(
        id=plan.id,
        goal_id=plan.goal_id,
        week_year=plan.week_year,
        week_number=plan.week_number,
        week_code=f"{plan.week_year}-W{plan.week_number:02d}",
        start_date=plan.start_date,
        end_date=plan.end_date,
        status=plan.status,
        capacity_percentage=plan.capacity_percentage,
        reflection_difficulty=plan.reflection_difficulty,
        reflection_note=plan.reflection_note,
        target_hours=plan.target_hours,
        completed_hours=plan.completed_hours,
        suggested_busy=SuggestedBusyPeriod(**occasion) if occasion and plan.end_date >= date.today() else None,
        tasks=[WeeklyTaskResponse.model_validate(t) for t in sorted(plan.tasks, key=lambda t: t.order_index)],
    )


async def find_plan(session: AsyncSession, goal_id: UUID, year: int, week: int) -> WeeklyPlan | None:
    return await session.scalar(
        select(WeeklyPlan)
        .where(WeeklyPlan.goal_id == goal_id, WeeklyPlan.week_year == year, WeeklyPlan.week_number == week)
        .options(selectinload(WeeklyPlan.tasks))
        .execution_options(populate_existing=True)
    )


async def weekly_plan(session: AsyncSession, user_id: str, goal_id: UUID, year: int, week: int) -> WeeklyPlan:
    """The plan of a week, made on first use. A past week that was never planned does not exist."""
    start, end = week_bounds(year, week)
    today = date.today()
    goal = await owned_goal(session, goal_id, user_id)
    plan = await find_plan(session, goal_id, year, week)
    if end < today:
        if plan is None:
            raise not_found("weekly-plan")
        return plan
    if plan and _from_roadmap(plan):
        return plan
    if start > today + PLAN_AHEAD:
        raise Problem(422, "invalid-week", "Weeks can be planned up to 8 weeks ahead")
    await lock_person(session, user_id)
    plan = await find_plan(session, goal_id, year, week)
    if plan is None:
        capacity = await _capacity(session, goal_id, start, end)
        plan = WeeklyPlan(
            user_id=user_id,
            goal_id=goal_id,
            week_year=year,
            week_number=week,
            start_date=start,
            end_date=end,
            status="active" if capacity == 100 else "busy",
            capacity_percentage=capacity,
            target_hours=await hours_of(session, goal, year, week, capacity),
            completed_hours=0.0,
            tasks=[],
        )
        session.add(plan)
        await session.flush()
    if not _from_roadmap(plan) and plan.target_hours > 0 and goal.status == "active":
        roadmap = await current_roadmap(session, goal_id)
        milestone = next((m for m in roadmap.milestones if m.status == "in_progress"), None) if roadmap else None
        if roadmap and milestone:
            carried = await _carry_over(session, plan, roadmap) if start <= today <= end else []
            await _tasks(session, plan, milestone, carried)
    await session.commit()
    found = await find_plan(session, goal_id, year, week)
    if found is None:  # the goal was deleted meanwhile
        raise not_found("weekly-plan")
    return found


async def hours_of(session: AsyncSession, goal: Goal, year: int, week: int, capacity: int) -> float:
    """The person's weekly hours, less what a busy period or an accepted change of this week leaves."""
    accepted = await session.scalar(
        select(func.min(PlanChange.after)).where(
            PlanChange.goal_id == goal.id,
            PlanChange.week_year == year,
            PlanChange.week_number == week,
            PlanChange.kind != "missed",
            PlanChange.status == "accepted",
        )
    )
    normal = goal.weekly_hours * capacity / 100.0
    return normal if accepted is None else min(normal, float(accepted))


def refit(plan: WeeklyPlan, hours: float) -> None:
    """Fewer hours take work from the end of the roadmap's open tasks; done, carried and own tasks stay."""
    plan.target_hours = hours
    over = sum(task.estimated_hours for task in plan.tasks) - hours
    for task in sorted(plan.tasks, key=lambda t: t.order_index, reverse=True):
        if over <= 0:
            return
        if task.status != "pending" or task.is_own or task.is_carried_over:
            continue
        if task.estimated_hours - over >= MIN_TASK_HOURS:
            task.estimated_hours -= over
            return
        over -= task.estimated_hours
        plan.tasks.remove(task)


def _from_roadmap(plan: WeeklyPlan) -> bool:
    """Whether the roadmap already filled this week; the person's own tasks do not count."""
    return any(not task.is_own for task in plan.tasks)


async def _capacity(session: AsyncSession, goal_id: UUID, start: date, end: date) -> int:
    marked = await session.scalar(
        select(func.min(BusyPeriod.capacity_percentage)).where(
            BusyPeriod.goal_id == goal_id, BusyPeriod.start_date <= end, BusyPeriod.end_date >= start
        )
    )
    return 100 if marked is None else int(marked)


def _again(task: WeeklyTask, plan: WeeklyPlan, index: int) -> WeeklyTask:
    """The same work in a later week. Its day is chosen anew."""
    return WeeklyTask(
        weekly_plan_id=plan.id,
        milestone_id=task.milestone_id,
        resource_id=task.resource_id,
        library_item_id=task.library_item_id,
        is_own=task.is_own,
        title=task.title,
        description=task.description,
        estimated_hours=task.estimated_hours,
        important=task.important,
        url=task.url,
        order_index=index,
        status="pending",
        is_carried_over=True,
        original_task_id=task.id,
    )


async def move_to_next_week(session: AsyncSession, task: WeeklyTask, user_id: str) -> WeeklyTask:
    """An open task leaves its week and stands in the next one."""
    plan, task_id = task.weekly_plan, task.id
    year, week, _ = get_jalali_week_info(plan.end_date + timedelta(days=1))
    following = await weekly_plan(session, user_id, plan.goal_id, year, week)  # commits
    task = await owned_task(session, task_id, user_id)
    if task.status != "pending":
        raise Problem(409, "task-closed", "Only an open task can move")
    task.status = "skipped"
    moved = _again(task, following, max((t.order_index for t in following.tasks), default=-1) + 1)
    session.add(moved)
    if following.status == "completed":
        following.status = "active"
    if all(t.status != "pending" for t in task.weekly_plan.tasks):
        task.weekly_plan.status = "completed"
    await session.flush()
    return moved


async def _carry_over(session: AsyncSession, plan: WeeklyPlan, roadmap: Roadmap) -> list[WeeklyTask]:
    """Up to three unfinished tasks of earlier weeks move here, once and without blame."""
    rows = await session.scalars(
        select(WeeklyTask)
        .join(WeeklyPlan)
        .where(
            WeeklyPlan.goal_id == plan.goal_id,
            WeeklyPlan.end_date < plan.start_date,
            WeeklyTask.status == "pending",
            or_(
                WeeklyTask.is_own,
                WeeklyTask.milestone_id.in_([m.id for m in roadmap.milestones if m.status == "in_progress"]),
            ),
        )
        .order_by(WeeklyPlan.start_date.desc(), WeeklyTask.order_index)
        .limit(3)
    )
    moved = []
    for index, task in enumerate(rows.all()):
        task.status = "skipped"
        moved.append(_again(task, plan, index))
    session.add_all(moved)
    await session.flush()
    return moved


async def _tasks(session: AsyncSession, plan: WeeklyPlan, milestone: Milestone, carried: list[WeeklyTask]) -> None:
    """Share the week's hours among the milestone's resources and project, minus what was already studied."""
    ids = [UUID(str(r["resource_id"])) for r in milestone.learning_resources]
    found = await session.scalars(
        select(LearningResource).where(LearningResource.id.in_(ids), LearningResource.status == "active")
    )
    resources = {row.id: row for row in found.all()}
    planned = await session.execute(
        select(WeeklyTask.resource_id, func.sum(WeeklyTask.estimated_hours))
        .where(WeeklyTask.milestone_id == milestone.id, WeeklyTask.status.in_([*DONE, "pending"]))
        .group_by(WeeklyTask.resource_id)
    )
    spent: dict[UUID | None, float] = {resource_id: float(hours) for resource_id, hours in planned.all()}
    share = milestone.estimated_hours_max / max(1, len(resources) + len(milestone.practice_projects))
    work: list[tuple[UUID | None, str, str | None, float]] = [
        (r.id, r.title, None, (r.duration_hours or share) - spent.get(r.id, 0.0))
        for r in (resources[i] for i in ids if i in resources)
    ]
    work += [
        (None, project.title, project.brief, project.estimated_hours - spent.get(None, 0.0))
        for project in milestone.practice_projects
        if project.status != "completed"
    ]
    own = [task for task in plan.tasks if task.is_own]
    budget = plan.target_hours - sum(task.estimated_hours for task in [*carried, *own])
    tasks: list[tuple[WeeklyTask, float]] = []
    for resource_id, title, description, remaining in work:
        hours = int(min(MAX_TASK_HOURS, remaining, budget) * 2) / 2  # half-hour steps, never over the budget
        if hours < MIN_TASK_HOURS or len(carried) + len(tasks) >= MAX_TASKS:
            continue
        budget -= hours
        task = WeeklyTask(
            weekly_plan_id=plan.id,
            milestone_id=milestone.id,
            resource_id=resource_id,
            title=title[:255],
            description=description,
            estimated_hours=hours,
            order_index=len(carried) + len(tasks),
            status="pending",
        )
        tasks.append((task, remaining - hours))
    for task, left in tasks:  # few items still fill the week, up to the length of the material
        more = int(min(left, budget) * 2) / 2
        if more > 0:
            task.estimated_hours += more
            budget -= more
    session.add_all([task for task, _ in tasks])


async def add_own_task(session: AsyncSession, plan: WeeklyPlan, user_id: str, request: OwnTaskRequest) -> WeeklyTask:
    if plan.end_date < date.today():
        raise Problem(422, "invalid-week", "A past week cannot get new tasks")
    if sum(task.is_own for task in plan.tasks) >= MAX_OWN_TASKS:
        raise Problem(409, "too-many-tasks", f"A week holds at most {MAX_OWN_TASKS} tasks of your own", limit=MAX_OWN_TASKS)
    item = await owned_item(session, user_id, request.library_item_id) if request.library_item_id else None
    task = WeeklyTask(
        weekly_plan_id=plan.id,
        library_item_id=item.id if item else None,
        title=(request.title or (item.title if item else ""))[:255],
        estimated_hours=request.estimated_hours,
        order_index=max((task.order_index for task in plan.tasks), default=-1) + 1,
        status="pending",
        is_own=True,
        day=request.day,
        important=request.important,
        url=request.url,
    )
    session.add(task)
    if plan.status == "completed":
        plan.status = "active"
    return task


async def owned_task(session: AsyncSession, task_id: UUID, user_id: str) -> WeeklyTask:
    task = await session.scalar(
        select(WeeklyTask)
        .join(WeeklyPlan)
        .where(WeeklyTask.id == task_id, WeeklyPlan.user_id == user_id)
        .options(selectinload(WeeklyTask.weekly_plan).selectinload(WeeklyPlan.tasks))
        .with_for_update(of=WeeklyPlan)
    )
    if task is None:
        raise not_found("task")
    return task


async def update_task(
    session: AsyncSession, task: WeeklyTask, user_id: str, change: WeeklyTaskCompleteRequest
) -> WeeklyTask:
    if change.status == "alternative":
        other = (
            await session.get(LearningResource, change.alternative_resource_id)
            if change.alternative_resource_id
            else None
        )
        if other is None or other.status != "active":
            raise Problem(409, "resource-unavailable", "Choose an active resource of the catalogue")
        task.resource_id = other.id
    task.status = change.status
    task.completed_at = datetime.now(UTC) if change.status in DONE else None
    task.actual_minutes = change.actual_minutes if change.status in DONE else None
    if change.note is not None:
        task.note = change.note
    plan = task.weekly_plan
    plan.completed_hours = round(sum(hours_done(t) for t in plan.tasks), 2)
    if all(t.status != "pending" for t in plan.tasks):
        plan.status = "completed"
    await AntiSpamService(session).record_user_response(user_id)
    return task


def hours_done(task: WeeklyTask) -> float:
    if task.status not in DONE:
        return 0.0
    return task.actual_minutes / 60 if task.actual_minutes else task.estimated_hours


async def reflect(
    session: AsyncSession, plan: WeeklyPlan, user_id: str, reflection: WeeklyReflectionRequest
) -> WeeklyPlan:
    plan.reflection_difficulty = reflection.reflection_difficulty
    plan.reflection_note = reflection.reflection_note
    plan.reflected_at = datetime.now(UTC)
    await AntiSpamService(session).record_user_response(user_id)
    return plan


async def adaptive_review(session: AsyncSession, goal: Goal) -> AdaptiveReplanningSuggestionResponse:
    """Looks at finished weeks only; the current week is still open."""
    rows = await session.scalars(
        select(WeeklyPlan)
        .where(WeeklyPlan.goal_id == goal.id, WeeklyPlan.end_date < date.today())
        .order_by(WeeklyPlan.start_date.desc())
        .limit(6)
    )
    plans = rows.all()
    worked = [p for p in plans if p.target_hours > 0]
    rates = [p.completed_hours / p.target_hours for p in worked]
    hard = sum(p.reflection_difficulty == "hard" for p in plans)
    replan, reason = should_trigger_adaptive_replanning(recent_completion_rates=rates, hard_reflection_count=hard)
    low = 0
    for rate in rates:
        if rate >= 0.5:
            break
        low += 1
    suggested = None
    if replan and worked:
        recent = worked[:3]
        real = sum(p.completed_hours for p in recent) / len(recent)
        suggested = float(min(goal.weekly_hours, max(2, round(real))))
    return AdaptiveReplanningSuggestionResponse(
        should_replan=replan,
        reason=reason,
        consecutive_low_weeks=low,
        hard_reflection_count=hard,
        suggested_capacity_hours=suggested,
    )
