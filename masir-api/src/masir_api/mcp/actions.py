"""Every action of the pages, for the assistant. One line here gives one MCP tool.

A tool calls the page's own REST route in this process with the caller's own token, so permissions, validation,
limits and records are the same code. ``read`` looks and ``write`` changes the person's own things, after Core's
policy for agents; ``outward`` (it reaches another person, or cannot be taken back) waits for a yes; ``critical``
never acts. A route that only a person may use opens to
Resana's own assistant only through the tools in ``OPENED``, after that gate; outside apps are refused. For everything
else that stays the person's, the tool answers with the page and what to fill in there. ``COVERED`` and ``NO_TOOL`` name the other routes, and a test compares the
three lists with the API. docs/agent-actions.md is printed from here by ``python -m masir_api.mcp.actions``.
"""

import inspect
import os
import re
import sys
import typing
from collections.abc import Awaitable, Callable, Iterator
from contextlib import nullcontext
from dataclasses import dataclass
from typing import Annotated, Any, Literal

import httpx
from fastapi import BackgroundTasks, Request, Response
from fastapi.params import Depends as DependsMarker
from fastapi.params import Query as QueryMarker
from fastapi.routing import APIRoute
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, BeforeValidator, Field
from pydantic_core import to_jsonable_python

from masir_api.core_auth import Principal, passed_the_gate
from masir_api.core_client import CoreError, path_id
from masir_api.mcp.parts import ROWS, Part, View, has_list, page_of, rows_of
from masir_api.mcp.waiting import WORKING, answers_first, in_time, key_of, once
from masir_api.mcp_auth import allowed, asked, caller, outward_gate
from masir_api.routes import (
    adapt,
    courses,
    goals,
    library,
    me,
    ops,
    org,
    privacy,
    readiness,
    resources,
    review,
    roadmaps,
    roles,
    settings,
    skills,
    study_groups,
    subscription,
    weekly,
)

Kind = Literal["read", "write", "outward", "critical"]
API = "/api/v1"
# opened by the owner to Resana's own assistant only (``outside: false`` in the manifest); they work as soon as Core gives
# them, and until then the tools answer with the page
OURS_ONLY = frozenset({"masir.resources:write", "masir.settings:write", "masir.org:read"})
AGENT_SCOPES = frozenset({"masir.roles:read", "masir.goals:read", "masir.goals:write", *OURS_ONLY})
# person-only routes the owner opened to Resana's own assistant on 24 December 2026, through these tools only
OPENED = frozenset(
    {
        # own library
        "list_my_library", "get_library_item", "add_library_item", "start_course", "read_course_link",
        "update_library_item", "list_saved_courses", "save_course",
        # cards
        "list_due_cards", "list_item_cards", "add_card", "draft_cards", "answer_card",
        # tasks of the week
        "add_weekly_task", "remove_weekly_task",
        # steps
        "update_milestone", "move_milestone", "complete_milestone", "save_project_work", "remove_course_from_step",
        "add_step_exercise", "mark_step_exercise", "remove_step_exercise",
        # skills
        "rate_my_skills", "remove_my_skill", "suggest_skills_from_profile",
        # study groups
        "list_study_groups", "add_group_topic", "remove_group_topic", "leave_study_group",
        # reminder settings
        "get_reminder_settings", "update_reminder_settings",
        # what an organisation may read of its cohorts; changing them stays with the person
        "list_organization_cohorts", "get_cohort_progress", "list_cohort_members",
    }
)  # fmt: skip
# these wait for a model or for another site, which can take longer than Core waits for a tool
SLOW = frozenset({"draft_cards", "read_course_link"})
PUBLIC_SCOPE = "masir.roles:read"  # what a visitor may read, an assistant reads with this one
NAMES = {"resource_id": "course_id"}  # what the routes call a thing, and what the tools call it
HINTS = {
    "year": "Jalali year, for example 1405",
    "week": "Jalali week of the year, 1 to 53",
    "month": "Jalali month, 1 to 12",
    "quiet_hours_start": "Start of silence, local HH:MM only. آغاز سکوت یادآورها به وقت محلی، بدون ثانیه",
    "quiet_hours_end": "End of silence, local HH:MM only, possibly the next day. پایان سکوت یادآورها به وقت محلی، بدون ثانیه",
}


def _whole_minute(value: Any) -> Any:
    """Accept a local HH:MM:00 copied from the settings response. Never round or convert a zone."""
    if isinstance(value, str) and len(value) == 8 and value.endswith(":00"):
        return value[:5]
    return value


QuietMinute = Annotated[
    str,
    Field(strict=True, min_length=5, max_length=5, pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$"),
    BeforeValidator(_whole_minute),
]


@dataclass(frozen=True)
class Action:
    name: str
    kind: Kind
    route: str
    page: str  # the page that shows the result, with the tool's own argument names
    text: str  # the first sentence says the action in the words people use: Core finds a tool by it
    undo: str | None = None
    whole: tuple[str, ...] = ()  # the route replaces these, so the caller must send them
    without: tuple[str, ...] = ()  # fields a tool does not need
    narrow: tuple[tuple[str, Any], ...] = ()  # fields that take less than on the page


GOAL = "/goals/{goal_id}"
MAP = "/roadmaps/{roadmap_id}"
STEP = "/roadmaps/{roadmap_id}/{milestone_id}"
OWN = "/saved?view=own"
ITEM = "/saved/{item_id}"
MONTH = "/month?m={year}-{month}"
PROGRAM = "/programs/{cohort_id}"

ACTIONS = (
    # roles and the market
    Action("list_roles", "read", "GET /roles", "/roles", "Search the target roles (jobs) a person can plan for."),
    Action("get_role", "read", "GET /roles/{slug}", "/roles/{slug}", "Read one role: the skills it needs and at which level. Takes the slug or the id."),
    Action("list_role_openings", "read", "GET /roles/{role_id}/openings", "/roles/{role_id}", "See open job postings for a role in Jaryan now."),
    Action("get_labour_market", "read", "GET /labour-market", "/roles", "Read Iran's official unemployment and participation rates of the last eight quarters."),
    Action("compare_career_paths", "read", "GET /goals/compare", "/compare", "Compare two or three roles for the person: missing skills, study hours and open jobs."),
    # goals
    Action("list_goals", "read", "GET /goals", "/goals", "List the person's career goals."),
    Action("get_goal", "read", "GET /goals/{goal_id}", GOAL, "Read one career goal."),
    Action("update_goal", "write", "PATCH /goals/{goal_id}", GOAL, "Change a goal's weekly hours or target, or pause, resume, finish or give it up. Send only what changes.", undo="update_goal with the earlier values"),
    Action("delete_goal", "critical", "DELETE /goals/{goal_id}", GOAL, "Delete a goal with its roadmaps and weekly plans for good."),
    Action("get_goal_opportunities", "read", "GET /goals/{goal_id}/opportunities", GOAL, "Find jobs, skill tests, mentors and interview practice for a goal in the other Resana products, for its four most important missing skills."),
    Action("get_readiness", "read", "GET /me/readiness", "/goals", "See how much of a role's requirements the person covers and what is missing. It is not a chance of being hired."),
    Action("get_readiness_history", "read", "GET /goals/{goal_id}/readiness/history", GOAL, "See how the coverage of a goal's requirements changed over time."),
    # skills
    Action("search_skills", "read", "GET /skills", "/skills", "Search skills by name to get their ids. At most fifty of the total are listed, the closest first: use more of the name."),
    Action("get_skill_levels", "read", "GET /skills/{skill_id}/assessment", "/skills", "Read what each level (0 to 4) of a skill means, before the person rates it."),
    Action("list_my_skills", "read", "GET /me/skills", "/skills", "List the person's own skills and levels."),
    Action("rate_my_skills", "write", "POST /me/skills", "/skills", "Add skills or change their level, with the level the person says. Never guess a level.", undo="rate_my_skills with the earlier level, or remove_my_skill"),
    Action("remove_my_skill", "write", "DELETE /me/skills/{skill_id}", "/skills", "Remove a skill from the person's list.", undo="rate_my_skills with the earlier level"),
    Action("suggest_skills_from_profile", "read", "POST /me/skills/import-profile", "/skills", "Import skills from the Resana profile as suggestions for the person to rate. Nothing is saved."),
    # roadmaps
    Action("make_roadmap", "write", "POST /roadmaps", "/goals/{goal_id}/roadmaps", "Make a new roadmap for a goal the person already has. It takes a while and ends as a draft; ask get_roadmap_job for the state.", undo="cancel_roadmap_job"),
    Action("get_roadmap_job", "read", "GET /jobs/{job_id}", "/goals", "See whether a roadmap that is being made is ready."),
    Action("cancel_roadmap_job", "write", "POST /jobs/{job_id}/cancel", "/goals", "Stop making a roadmap. No draft is kept.", undo="make_roadmap"),
    Action("list_roadmaps", "read", "GET /roadmaps", "/goals", "List the person's roadmaps, drafts and the active one."),
    Action("get_roadmap", "read", "GET /roadmaps/{roadmap_id}", MAP, "Read a roadmap with its steps (milestones), courses and projects."),
    Action("activate_roadmap", "outward", "POST /roadmaps/{roadmap_id}/activate", MAP, "Start following a draft roadmap. The roadmap followed before it is archived for good."),
    Action("update_milestone", "write", "PUT /roadmaps/{roadmap_id}/milestones/{milestone_id}", STEP, "Edit a step (milestone) of a roadmap: title, text, hours, or start and skip it. Send only what changes; complete_milestone finishes a step.", undo="update_milestone with the earlier values", narrow=(("status", Literal["not_started", "in_progress", "skipped"]),)),
    Action("move_milestone", "write", "POST /roadmaps/{roadmap_id}/milestones/swap", MAP, "Change the order of a roadmap: swap two steps by their place.", undo="move_milestone with the two places exchanged"),
    Action("complete_milestone", "outward", "POST /roadmaps/{roadmap_id}/milestones/{milestone_id}/complete", STEP, "Mark a step (milestone) as completed, when the person says it is done. Connected Resana products are told."),
    Action("save_project_work", "write", "PUT /practice-projects/{project_id}", MAP, "Save progress on a practice project: finished steps, self check and the link of the result. It replaces what was saved, so read get_roadmap first and send everything.", undo="save_project_work with the earlier values", whole=("done", "self_check")),
    # courses and exercises of a step
    Action("list_step_courses", "read", "GET /milestones/{milestone_id}/courses", "/goals", "Suggest courses of the catalogue for the skills of one roadmap step: the best sixty. find_courses searches all of them."),
    Action("remove_course_from_step", "write", "DELETE /milestones/{milestone_id}/courses/{resource_id}", STEP, "Take a course out of a roadmap step.", undo="add_course_to_plan"),
    Action("list_step_exercises", "read", "GET /milestones/{milestone_id}/exercises", "/goals", "List the practice exercises the person put into a roadmap step."),
    Action("add_step_exercise", "write", "POST /milestones/{milestone_id}/exercises", "/goals", "Add a practice exercise to a roadmap step. The id comes from find_exercises.", undo="remove_step_exercise"),
    Action("mark_step_exercise", "write", "PATCH /milestones/{milestone_id}/exercises/{exercise_id}", "/goals", "Mark a practice exercise of a step as done or not done.", undo="mark_step_exercise with the opposite value"),
    Action("remove_step_exercise", "write", "DELETE /milestones/{milestone_id}/exercises/{exercise_id}", "/goals", "Remove a practice exercise from a roadmap step.", undo="add_step_exercise"),
    # the week
    Action("add_weekly_task", "write", "POST /weekly-plans/{year}/{week}/tasks", "/week", "Add the person's own task to a week, or something of their library.", undo="remove_weekly_task"),
    Action("remove_weekly_task", "write", "DELETE /weekly-plans/{year}/{week}/tasks/{task_id}", "/week", "Remove a task the person added to a week. A task of the roadmap is skipped with log_progress.", undo="add_weekly_task"),
    Action("reflect_on_week", "write", "POST /weekly-plans/{year}/{week}/reflection", "/week", "Save how hard a week was and a note about it.", undo="reflect_on_week with the earlier values"),
    Action("list_busy_weeks", "read", "GET /goals/{goal_id}/busy-periods", "/week", "List the weeks marked as busy."),
    Action("check_plan_pace", "read", "GET /weekly-plans/adaptive-review", "/week", "Check whether the weekly plan is too heavy and should change."),
    Action("list_plan_changes", "read", "GET /goals/{goal_id}/plan-changes", "/week/changes?goal={goal_id}", "List suggested changes of the plan for missed weeks and holidays."),
    Action("decide_plan_change", "outward", "POST /plan-changes/{change_id}/decision", "/week/changes", "Accept or decline a suggested change of the plan. It cannot be decided twice."),
    Action("turn_off_calendar_link", "critical", "DELETE /me/calendar-feed", "/reminders", "Turn off the private calendar link. The old link never works again."),
    # courses
    Action("get_course", "read", "GET /resources/{resource_id}", "/resources/{course_id}", "Read one course of the catalogue."),
    Action("find_course_alternatives", "read", "GET /resources/{resource_id}/alternatives", "/resources/{course_id}", "Find other courses that teach the same skill: the best three. find_courses finds more."),
    Action("list_course_sites", "read", "GET /course-sources", "/resources", "List the course websites Masir reads, and when."),
    Action("list_saved_courses", "read", "GET /me/resources", "/saved", "List the courses the person saved."),
    Action("save_course", "write", "POST /resources/{resource_id}/save", "/resources/{course_id}", "Save a course for later, or take it off the saved list.", undo="save_course with the opposite value"),
    Action("rate_course", "outward", "POST /resources/{resource_id}/rate", "/resources/{course_id}", "Rate a course from 1 to 5. The mean of all ratings is shown to everybody.", undo="rate_course with the earlier rating"),
    Action("report_broken_course", "outward", "POST /resources/{resource_id}/report-broken", "/resources/{course_id}", "Report a course whose link is broken or blocked. Resana staff read it."),
    # the library
    Action("list_my_library", "read", "GET /me/library", OWN, "List the person's own books and courses. Use progress_only for progress totals and titles without notes or private links."),
    Action("get_library_item", "read", "GET /me/library/{item_id}", ITEM, "Read one item of the person's library with its notes."),
    Action("add_library_item", "write", "POST /me/library", OWN, "Add a book, course or article to the person's library, with the author and address they named.", undo="the person removes it on the page"),
    Action("start_course", "write", "POST /me/library/start", OWN, "Start a course of the catalogue: follow its progress, notes and certificate in the library.", undo="the person removes it on the page"),
    Action("read_course_link", "read", "POST /me/library/read-link", OWN, "Read what a course page says about itself from its address. Nothing is stored."),
    Action("update_library_item", "write", "PATCH /me/library/{item_id}", ITEM, "Change progress, notes, certificate link or title of a library item. Send only what changes.", undo="update_library_item with the earlier values"),
    Action("remove_library_item", "critical", "DELETE /me/library/{item_id}", ITEM, "Delete an item of the library with its notes and cards for good."),
    # review cards and the month
    Action("list_due_cards", "read", "GET /me/cards", "/review", "List the review cards (flashcards) that are due today."),
    Action("list_item_cards", "read", "GET /me/library/{item_id}/cards", ITEM, "List the review cards of a library item."),
    Action("add_card", "write", "POST /me/library/{item_id}/cards", ITEM, "Add a review card (flashcard) with a question and an answer.", undo="the person removes it on the page", without=("made_by", "quote")),
    Action("draft_cards", "read", "POST /me/library/{item_id}/cards/draft", ITEM, "Draft review cards with AI from the notes of a library item. Nothing is saved."),
    Action("answer_card", "write", "POST /me/cards/{card_id}/answer", "/review", "Record whether the person knew a review card.", undo="nothing to undo: the card comes back by itself"),
    Action("remove_card", "critical", "DELETE /me/cards/{card_id}", "/review", "Delete a review card for good."),
    Action("get_month_review", "read", "GET /me/months/{year}/{month}", MONTH, "Review a month: finished tasks, hours, steps and courses."),
    Action("share_month", "critical", "POST /me/months/{year}/{month}/share", MONTH, "Share a month's review by a public link. The person chooses the parts and gets the link on the page."),
    Action("stop_sharing_month", "outward", "DELETE /me/months/{year}/{month}/share", MONTH, "Stop sharing a month. The public link stops working for everybody and never works again."),
    # study groups and cohorts
    Action("list_study_groups", "read", "GET /me/study-groups", "/study-groups", "List the person's study groups and their topics."),
    Action("create_study_group", "critical", "POST /me/study-groups", "/study-groups", "Create a study group. Its invitation code is shown to the person once, on the page."),
    Action("join_study_group", "critical", "POST /me/study-groups/join", "/study-groups", "Join a study group with the code somebody gave the person. The person types the code on the page."),
    Action("renew_study_group_code", "critical", "POST /me/study-groups/{group_id}/code", "/study-groups", "Make a new invitation code for a study group. The old one ends, and the new one is shown on the page."),
    Action("add_group_topic", "outward", "POST /me/study-groups/{group_id}/topics", "/study-groups", "Add a topic with a date to a study group. The group id from list_study_groups, a title and a date are enough; no roadmap or goal is needed. Everybody in it sees it.", undo="remove_group_topic"),
    Action("remove_group_topic", "outward", "DELETE /me/study-groups/{group_id}/topics/{topic_id}", "/study-groups", "Remove a topic from a study group, for everybody in it.", undo="add_group_topic"),
    Action("leave_study_group", "outward", "DELETE /me/study-groups/{group_id}/membership", "/study-groups", "Leave a study group. Coming back needs a code, and the group ends when its last member leaves."),
    Action("list_my_cohorts", "read", "GET /me/cohorts", "/cohorts", "List the learning programs (cohorts) the person joined and what they share there."),
    Action("join_cohort", "critical", "POST /org/join", "/cohorts", "Join an organisation's learning program (cohort) with a code. The person types the code and agrees to what is shared on the page."),
    Action("change_cohort_sharing", "critical", "PATCH /me/cohorts/{cohort_id}", "/cohorts", "Change whether an organisation sees the person's own progress in a cohort, or totals only. It is the person's consent, so they give it on the page."),
    Action("leave_cohort", "outward", "DELETE /me/cohorts/{cohort_id}", "/cohorts", "Leave a learning program (cohort). Coming back needs a code."),
    Action("list_organization_cohorts", "read", "GET /org/cohorts", "/programs", "List the learning programs (cohorts) of the organisation, for its admin."),
    Action("get_cohort_progress", "read", "GET /org/cohorts/{cohort_id}/analytics", PROGRAM, "Read a cohort's progress as totals, with the five skills missing most, for its admin. Below ten members nothing is shown."),
    Action("list_cohort_members", "read", "GET /org/cohorts/{cohort_id}/members", PROGRAM, "Read the progress of the cohort members who agreed to share it, for its admin."),
    Action("create_cohort", "critical", "POST /org/cohorts", "/programs", "Create a learning program (cohort) for the organisation. Its join code is shown once, on the page."),
    Action("close_cohort", "critical", "POST /org/cohorts/{cohort_id}/close", PROGRAM, "Close a learning program (cohort) for good, so that nobody can join any more."),
    # reminders, connections and the account
    Action("get_reminder_settings", "read", "GET /me/settings/notifications", "/reminders", "Read the person's reminder settings: channel, days, times and quiet hours."),
    Action(
        "update_reminder_settings", "write", "PUT /me/settings/notifications", "/reminders",
        "Change reminder settings. Send only the requested changes to the channel, schedule, quiet hours or pause status. "
        "For quiet hours (ساعات سکوت یادآورها), use quiet_hours_start then quiet_hours_end in local 24-hour HH:MM "
        "with ASCII digits only, without seconds, Z or a UTC offset. Keep that order across midnight. "
        "Omit all unrelated fields. "
        "After success confirm only the requested settings from the result, giving times in the same order and format.",
        undo="update_reminder_settings with the earlier values",
        narrow=(("quiet_hours_start", QuietMinute), ("quiet_hours_end", QuietMinute)),
    ),
    Action("list_connections", "read", "GET /me/connections", "/account", "List which Resana products may tell Masir about the person's skills."),
    Action("set_connection", "critical", "PUT /me/connections/{kind}", "/account", "Connect or disconnect another Resana product. It is the person's consent, and disconnecting deletes what it brought in."),
    Action("list_skill_evidence", "read", "GET /me/evidence/history", "/evidence", "Search the signed-in person’s full skill evidence by title, source or skill. For an assistant this returns only a link to the private history.", without=("page",)),
    Action("get_my_account", "read", "GET /me", "/account", "See the person's account and workspaces in Masir."),
    Action("get_my_plan", "read", "GET /me/subscription", "/account", "See the person's plan and what it includes."),
    Action("get_my_limits", "read", "GET /me/quota", "/account", "See how many roadmaps and goals the person has used and has left."),
    Action("export_my_data", "critical", "GET /me/export", "/account", "Download everything Masir holds about the person. The file is taken on the page."),
    Action("delete_my_data", "critical", "DELETE /me", "/account", "Delete everything Masir holds about the person, at once and for good."),
)  # fmt: skip

STAFF = "work of Resana staff: a member of staff does it on /staff"
# Routes behind the tools of tools.py, and those another tool answers as well.
COVERED = {
    "GET /me/evidence": "list_skill_evidence",
    "POST /goals": "create_career_plan",
    "GET /goals/{goal_id}/gaps": "get_skill_gaps",
    "GET /goals/{goal_id}/readiness": "get_readiness",
    "GET /roles/{role_id}/market": "get_market_demand",
    "GET /weekly-plans/{year}/{week}": "get_next_steps",
    "POST /weekly-plans/{year}/{week}/tasks/{task_id}/complete": "log_progress",
    "POST /weekly-plans/{year}/{week}/busy": "log_progress",
    "GET /resources": "find_courses",
    "GET /resources/compare": "compare_courses",
    "GET /exercises": "find_exercises",
    "POST /milestones/{milestone_id}/courses": "add_course_to_plan",
    "POST /me/settings/notifications/pause": "update_reminder_settings",
    "POST /me/settings/notifications/resume": "update_reminder_settings",
}
NO_TOOL = {
    "PUT /me/evidence/{entry_id}/link": "Only the owner can correct a project URL on /evidence after checking its current version.",
    "GET /me/cohorts/{cohort_id}/sharing-preview": "private consent preview for the member on /cohorts",
    "PATCH /weekly-plans/{year}/{week}/tasks/{task_id}": "arranging the days of a week by hand, on /week",
    "POST /weekly-plans/{year}/{week}/tasks/{task_id}/next-week": "one press beside the task, on /week",
    "GET /me/library/searches": "names for addresses of the course page; find_courses searches",
    "POST /me/library/searches": "names for addresses of the course page; find_courses searches",
    "DELETE /me/library/searches/{search_id}": "names for addresses of the course page; find_courses searches",
    "GET /goals/milestone-offer": "only the address behind a button of the milestone page",
    "POST /goals/{goal_id}/plan-changes/calendar": "raw file: the person picks the calendar file on /week/changes",
    "POST /me/calendar-feed": "a private address that works as a key: shown on /reminders only",
    "GET /me/calendar.ics": "raw file: downloaded on /reminders",
    "GET /calendar/feed/{token}.ics": "read by calendar apps with the private address",
    "GET /shared-months/{token}": "a public page opened with the secret in its link",
    "GET /ops/reports/broken-links": STAFF,
    "POST /ops/reports/broken-links/{report_id}/resolve": STAFF,
    "GET /ops/audits/counterfactual": STAFF,
    "POST /ops/audits/run": STAFF,
    "POST /ops/demand/{role_id}/recompute": STAFF,
    "GET /ops/sources": STAFF,
    "PUT /ops/sources/{key}": STAFF,
}
CUSTOM_TOOLS: dict[str, Kind] = {
    "search_records": "read",
    "create_career_plan": "write",
    "get_skill_gaps": "read",
    "get_next_steps": "read",
    "log_progress": "write",
    "get_market_demand": "read",
    "find_courses": "read",
    "compare_courses": "read",
    "find_exercises": "read",
    "add_course_to_plan": "write",
}
MODULES = (
    roles, goals, readiness, skills, roadmaps, courses, weekly, adapt, resources, library, review,
    study_groups, org, settings, me, subscription, privacy, ops,
)  # fmt: skip


def _routes() -> dict[str, APIRoute]:
    found = {}
    for module in MODULES:
        for route in module.router.routes:
            if isinstance(route, APIRoute):
                found.update({f"{method} {route.path.removeprefix(API)}": route for method in route.methods or ()})
    return found


ROUTES = _routes()


@dataclass(frozen=True)
class Input:
    name: str  # what the tool calls it
    source: str  # what the route calls it
    place: Literal["path", "query", "body"]
    annotation: Any
    default: Any = inspect.Parameter.empty


def _bare(annotation: Any) -> tuple[Any, tuple[Any, ...]]:
    if typing.get_origin(annotation) is Annotated:
        first, *rest = typing.get_args(annotation)
        return first, tuple(rest)
    return annotation, ()


def _noted(name: str, annotation: Any, marks: list[Any], description: str | None) -> Any:
    if text := description or HINTS.get(name):
        marks = [*marks, Field(description=text)]
    return Annotated[annotation, *marks] if marks else annotation


def _body(model: type[BaseModel], action: Action) -> Iterator[Input]:
    for name, field in model.model_fields.items():
        if name in action.without:
            continue
        tool_name = NAMES.get(name, name)
        kind: Any = dict(action.narrow).get(name, field.annotation)
        if field.is_required() or name in action.whole:
            yield Input(tool_name, name, "body", _noted(name, kind, field.metadata, field.description))
        else:
            # "not said" must stay different from the route's own default, or a small edit would reset the rest
            yield Input(tool_name, name, "body", _noted(name, kind | None, field.metadata, field.description), None)


def inputs(action: Action) -> list[Input]:
    """The tool's arguments, read from the route itself: its path, its query and the fields of its body."""
    route = ROUTES[action.route]
    hints = typing.get_type_hints(route.endpoint, include_extras=True)
    found: list[Input] = []
    for name, parameter in inspect.signature(route.endpoint).parameters.items():
        annotation, marks = _bare(hints[name])
        if name in ("limit", "offset") and action.kind == "read":
            continue  # ``part`` stands for both
        if any(annotation is kind for kind in (Request, Response, BackgroundTasks)):
            continue
        if name in action.without or any(isinstance(mark, DependsMarker) for mark in marks):
            continue
        tool_name = NAMES.get(name, name)
        if f"{{{name}}}" in route.path:
            found.append(Input(tool_name, name, "path", _noted(name, annotation, [], None)))
        elif inspect.isclass(annotation) and issubclass(annotation, BaseModel):
            found.extend(_body(annotation, action))
        else:
            query = next((mark for mark in marks if isinstance(mark, QueryMarker)), None)
            limits, about = (list(query.metadata), query.description) if query else ([], None)
            source = (query.alias if query else None) or name
            found.append(Input(tool_name, source, "query", _noted(name, annotation, limits, about), parameter.default))
    return sorted(found, key=lambda one: one.default is not inspect.Parameter.empty)


def _rule(action: Action, name: str, default: Any) -> Any:
    """What the route's own permission says: its ``scope``, and whether it is ``human_only``."""
    for dependency in ROUTES[action.route].dependant.dependencies:
        if hasattr(dependency.call, "scope"):
            return getattr(dependency.call, name)
    return default


def scope_of(action: Action) -> str:
    return str(_rule(action, "scope", PUBLIC_SCOPE))


def person_only(action: Action) -> bool:
    return bool(_rule(action, "human_only", False))


def acts_for_assistants(action: Action) -> bool:
    """Whether an assistant can get further than the link, with the scopes the manifest opens to agents."""
    opened = action.name in OPENED or not person_only(action)
    return opened and action.kind != "critical" and scope_of(action) in AGENT_SCOPES


def _in_parts(action: Action) -> bool:
    return action.kind == "read" and has_list(ROUTES[action.route].response_model)


def _pages(action: Action, part: int) -> dict[str, int]:
    """What a route that limits its own list is asked for: this part, or as many as it gives at once."""
    known = {field.name: field for field in ROUTES[action.route].dependant.query_params}
    if action.kind != "read" or "limit" not in known:
        return {}
    if action.name == "list_skill_evidence":
        return {"limit": ROWS, "page": part}
    if "offset" in known:
        return {"limit": ROWS, "offset": (part - 1) * ROWS}
    return {"limit": next(mark.le for mark in known["limit"].field_info.metadata if hasattr(mark, "le"))}


def _address(action: Action, values: dict[str, Any], result: Any = None) -> str:
    known = dict(values)
    if isinstance(result, dict) and result.get("roadmap_id"):
        known.setdefault("roadmap_id", result["roadmap_id"])
    page = action.page
    if any(known.get(name) is None for name in re.findall(r"\{(\w+)\}", page)):
        page = "/goals"
    web = os.environ.get("MASIR_WEB_URL", "http://localhost:3350").rstrip("/")
    return web + re.sub(r"\{(\w+)\}", lambda m: in_address(m[1], known[m[1]]), page)


def _refusal(status: int, said: Any, link: str) -> ToolError:
    problem = said if isinstance(said, dict) else {}
    slug = str(problem.get("type") or "unavailable").rsplit("/", 1)[-1]
    wrong = "; ".join(f"{one['loc'][-1]}: {one['msg']}" for one in problem.get("errors") or [])
    why = problem.get("detail") or "Masir did not answer"
    if status >= 500 or status == 429:
        advice = "Try again in a minute"
    elif status == 403:
        advice = "The page shows what the person may do"
    else:
        advice = "Correct it and try again, or do it on the page"
    return ToolError(f"{slug}: {why}{f' ({wrong})' if wrong else ''}. Nothing was changed. {advice}: {link}")


STILL = (
    "This is still being worked on. Call the same tool again now with exactly the same input: that waits for this "
    "result and is not counted again. Say nothing about the result until it is there."
)


NO_MODEL = (
    "No model answered, so there are no drafts, and nothing was changed. The result is the item with the person's own "
    "notes: write cards from them with add_card, or try this again later."
)
# what is read instead when no model answers
WITHOUT_AI = {"draft_cards": next(action for action in ACTIONS if action.name == "get_library_item")}


def _for_the_person(link: str, values: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "needs_person",
        "message": "Nothing was done: only the person may do this. Give them the link and what to fill in there.",
        "link": link,
        "to_fill_in": {name: value for name, value in values.items() if name != "code"},
    }


def in_address(name: str, value: Any) -> str:
    """One value inside an address. ``../x`` or ``x?y=1`` would reach another route than the one this tool names."""
    try:
        return path_id(name, value)
    except CoreError as exc:
        raise ToolError(
            f"invalid-field: {name} is not an id. Nothing was changed. Read the id from a list first."
        ) from exc


async def _ask_the_route(
    action: Action, person: Principal, ctx: Context, values: dict[str, Any], pages: dict[str, int]
) -> tuple[int, Any]:
    """The status and body of the page's own route, or ``WORKING`` when a slow one has not answered yet."""
    from masir_api.main import app  # main builds the MCP server, so it cannot be imported at the top

    parts: dict[str, dict[str, Any]] = {"path": {}, "query": {**pages}, "body": {}}
    for field in (fields := inputs(action)):
        if field.name in values:
            value = values[field.name]
            parts[field.place][field.source] = in_address(field.name, value) if field.place == "path" else value
    method, path = action.route.split(" ", 1)
    headers = {"Authorization": f"Bearer {person.token}"}
    request = ctx.request_context.request
    if request is not None and (organisation := request.headers.get("x-resana-org")):
        headers["X-Resana-Org"] = organisation
    through = passed_the_gate(person) if person.assistant and action.name in OPENED else nullcontext()

    async def ask() -> tuple[int, Any]:
        async with httpx.AsyncClient(transport=answers_first(app), base_url="http://localhost", timeout=None) as http:
            with through:
                response = await http.request(
                    method,
                    API + path.format(**parts["path"]),
                    params=parts["query"],
                    json=parts["body"] if any(f.place == "body" for f in fields) else None,
                    headers=headers,
                )
        try:
            return response.status_code, response.json() if response.content else None
        except ValueError:
            return response.status_code, None

    if action.name not in SLOW:
        return await ask()
    return await in_time(person.sub, key_of(action.name, values, headers.get("X-Resana-Org") or person.org_id), ask)


async def run(action: Action, ctx: Context, given: dict[str, Any]) -> dict[str, Any]:
    """One call of a tool: who asks, may they, does a person have to agree, then the page's own route."""
    person = await caller(ctx, None)
    scope = scope_of(action)
    fields = inputs(action)
    if action.name == "update_reminder_settings" and asked(ctx).keys() - {field.name for field in fields}:
        raise ToolError("invalid-field: unknown reminder setting. Nothing was changed.")
    # an empty value means "not said"; the routes keep what is not sent
    values = {
        f.name: value
        for f in fields
        if (value := to_jsonable_python(given.get(f.name))) is not None
        and not (f.place == "query" and f.default == "" and value == "")
    }
    for field in fields:
        if field.place == "path" and field.name in values:
            in_address(field.name, values[field.name])  # before a person is asked to agree
    link = _address(action, values)
    if person_only(action) and not person.is_human and not person.assistant:
        raise ToolError(
            f"forbidden: only the person or Resana's own assistant may do this. Nothing was changed: {link}"
        )
    # an assistant without the right gets the page to pass on: a link reads nothing and changes nothing
    opened = action.name in OPENED or not person_only(action)
    if action.kind == "critical" or (not person.is_human and (not opened or scope not in person.scopes)):
        return _for_the_person(link, values)
    allowed(person, scope)

    # A stored answer may include private results. Reach it only after the
    # same current grant, caller and human-review checks as a new request.
    async def perform() -> dict[str, Any]:
        return await _execute(action, ctx, person, given, values, link)

    request = ctx.request_context.request if action.kind != "read" else None
    if request is not None and (header := request.headers.get("idempotency-key")):
        key = key_of(action.name, [header, to_jsonable_python(given)], person.org_id)
        return await once(person.sub, key, perform)
    return await perform()


async def _execute(
    action: Action, ctx: Context, person: Principal, given: dict[str, Any], values: dict[str, Any], link: str
) -> dict[str, Any]:
    part = given.get("part", 1)
    first = action.text.split(". ")[0].rstrip(".")
    if action.kind != "read":
        said = ", ".join(f"{name}: {value}" for name, value in values.items())
        waiting = await outward_gate(
            person, tool=action.name, summary=f"{first} ({said})"[:500], payload=asked(ctx), kind=action.kind
        )
        if waiting and waiting["status"] == "needs_person":
            return _for_the_person(link, values)
        if waiting:
            return {**waiting, "message": "Nothing was done yet: the person must agree in Resana first.", "link": link}
    pages = _pages(action, part)
    status, raw = await _ask_the_route(action, person, ctx, values, pages)
    if status == WORKING and action.name in SLOW:
        return {"status": "working", "seconds": raw, "message": STILL, "link": link}
    if status == 503 and action.name in WITHOUT_AI:
        item = {"item_id": values["item_id"]}
        read, there = await _ask_the_route(WITHOUT_AI[action.name], person, ctx, item, {})
        if read < 400:
            return {"status": "without_ai", "message": NO_MODEL, "link": link, "result": View().of(there)}
    if status >= 400:
        raise _refusal(status, raw, link)
    answer: dict[str, Any] = {"status": "ok", "link": _address(action, values, raw)}
    if action.kind != "read":
        answer["changed"] = first
        answer["undo"] = action.undo or "This cannot be taken back."
    return answer | _result(action, raw, part, pages, progress_only=given.get("progress_only") is True)


def _result(action: Action, raw: Any, part: int, pages: dict[str, int], *, progress_only: bool) -> dict[str, Any]:
    answer: dict[str, Any] = {}
    if action.name in {"get_reminder_settings", "update_reminder_settings"}:
        # The signed-in HTTP page uses the owner field. A model already works
        # on behalf of that person and needs only the reminder preferences.
        raw = {key: value for key, value in raw.items() if key != "user_id"}
    if action.name == "list_my_library" and progress_only:
        # Count before paging and project at the product boundary. The original
        # lookup can still return notes when the person explicitly asks for them.
        complete = sum(row["progress"] == 100 for row in raw)
        new = sum(row["progress"] == 0 for row in raw)
        answer["progress"] = {
            "total": len(raw),
            "not_started": new,
            "in_progress": len(raw) - complete - new,
            "finished": complete,
            "part": part,
            "page_size": ROWS,
        }
        raw = [{key: row[key] for key in ("title", "author", "format", "progress")} for row in raw]
    return answer | _seen(action, raw, part, pages)


def _seen(action: Action, raw: Any, part: int, pages: dict[str, int]) -> dict[str, Any]:
    """The result, which part of a long list it is, and how to get the rest."""
    if action.name == "list_skill_evidence":
        # Keep the existing list response. The history route paginates before
        # serializing and includes a separate skill picker for the web UI.
        rows = View().of(raw["items"])
        page = page_of(part, ROWS, len(rows), raw["total"])
        return {
            "result": rows,
            "shown": {"list": page["shown"]},
            **({"more": page["more"]} if "more" in page else {}),
        }
    view = View(part)
    answer: dict[str, Any] = {"result": view.of(raw)}
    if "offset" in pages:  # the route sent this part only, and says how many there are
        total, (name, rows) = raw["pagination"]["total"], next((k, v) for k, v in raw.items() if isinstance(v, list))
        view.cuts[name] = rows_of(pages["offset"], len(rows), total)
        view.more = bool(rows) and pages["offset"] + len(rows) < total
    elif pages and raw["total"] > pages["limit"]:
        answer["note"] = f"Only the closest {pages['limit']} of {raw['total']} can be listed: search with more words."
    if view.cuts:
        answer["shown"] = view.cuts
    if view.more:
        answer["more"] = f"Call again with part {part + 1}." if _in_parts(action) else "The rest is on the page."
    return answer


def _tool(action: Action) -> Callable[..., Awaitable[dict[str, Any]]]:
    async def call(ctx: Context, **given: Any) -> dict[str, Any]:
        return await run(action, ctx, given)

    fields = inputs(action)
    if _in_parts(action):
        fields.append(Input("part", "part", "query", Part, 1))
    if action.name == "list_my_library":
        summary = Annotated[bool, Field(strict=True, description="Return progress only, without notes, IDs or URLs.")]
        fields.append(Input("progress_only", "progress_only", "query", summary, False))
    keyword = inspect.Parameter.KEYWORD_ONLY
    call.__name__ = action.name
    call.__annotations__ = {"ctx": Context, **{f.name: f.annotation for f in fields}, "return": dict[str, Any]}
    call.__signature__ = inspect.Signature(  # type: ignore[attr-defined]
        [
            inspect.Parameter("ctx", inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=Context),
            *(inspect.Parameter(f.name, keyword, annotation=f.annotation, default=f.default) for f in fields),
        ],
        return_annotation=dict[str, Any],
    )
    return call


def add_actions(server: MCPServer[Any]) -> None:
    for action in ACTIONS:
        server.add_tool(_tool(action), name=action.name, description=action.text)


def tools() -> dict[str, Kind]:
    """Every tool with its class, as deploy/resana/product.yaml must list them."""
    return {**CUSTOM_TOOLS, **{action.name: action.kind for action in ACTIONS}}


def table() -> str:
    """docs/agent-actions.md."""
    lines = [
        "# What the assistant can do in Masir",
        "",
        "Printed by `python -m masir_api.mcp.actions` from `masir-api/src/masir_api/mcp/actions.py`; do not edit it here.",
        "",
        "- `read` looks. `write` changes only the person's own plan and lists and can be undone. Core's policy can ask first.",
        "- `outward` reaches somebody else or cannot be taken back: an assistant waits until the person agrees in Resana.",
        "- `critical`: the tool does nothing. It answers with the page and what to fill in, and the person does it there.",
        "- Assistant `ours`: only Resana's own assistant, never an outside app. `link`: it answers like `critical`.",
        "",
        "| Action of the API | Tool | Class | Assistant | Page |",
        "|---|---|---|---|---|",
        "| `GET /goals` | `search_records` | read | ours | `/goals` |",
    ]
    by_route = {action.route: action for action in ACTIONS}
    classes = tools()
    for route in ROUTES:
        if action := by_route.get(route):
            acts = "link" if not acts_for_assistants(action) else "ours" if person_only(action) else "acts"
            lines.append(f"| `{route}` | `{action.name}` | {action.kind} | {acts} | `{action.page}` |")
        elif tool := COVERED.get(route):
            lines.append(f"| `{route}` | `{tool}` | {classes[tool]} | | |")
        else:
            lines.append(f"| `{route}` | none: {NO_TOOL.get(route, 'MISSING')} | | | |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.stdout.write(table())
