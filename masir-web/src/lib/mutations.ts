"use server";

import { toLatinDigits } from "@resana/ui/format";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { getLocale, getTranslations } from "next-intl/server";
import { getPathname } from "@/i18n/navigation";
import type { ActionResult } from "./action-result";
import { flag, int, list, pathId, settle, text } from "./actions";
import { call } from "./api/raw";
import { ORG_COOKIE } from "./constants";
import { env } from "./env";
import { latin } from "./form";
import { getMe } from "./session";
import type { CalendarWeek, CardDraft, LinkFacts, SkillSuggestion } from "./types";
import { thisWeek } from "./week";

type Method = "POST" | "PUT" | "PATCH" | "DELETE";
/** A free model may take a minute and a half. */
const SLOW = 110_000;

const send = async <T,>(method: Method, path: string, body?: unknown, timeout?: number) => settle(await call<T>(method, `/api/v1${path}`, { body, timeout }));

/** For an organisation's admin: the organisation the page showed, as the API checks it. */
const forOrg = async <T,>(method: Method, path: string, body?: unknown) =>
  settle(await call<T>(method, `/api/v1${path}`, { body, org: (await getMe())?.org_id ?? null }));

async function go(href: string): Promise<never> {
  redirect(getPathname({ href: href as "/", locale: await getLocale() }));
}

// ---- goals and skills

/** `level_<skill id>` fields of a form as the API's list; an unanswered skill is left out. */
function ratings(form: FormData) {
  return [...form.keys()]
    .filter((name) => name.startsWith("level_"))
    .flatMap((name) => {
      const level = int(form, name);
      return level === undefined ? [] : [{ skill_id: name.slice(6), level }];
    });
}

const WHOLE_NUMBER = /^(?:\d+|\d{1,3}([,٬ \u00a0\u202f])\d{3}(?:\1\d{3})*)$/u;

/** Validate before posting any ratings. A blank price removes a limit, while zero means free courses only. */
async function goalInputs(form: FormData, creating: boolean) {
  const hours = toLatinDigits(text(form, "weekly_hours") ?? "");
  const target = toLatinDigits(text(form, "target") ?? "");
  const price = toLatinDigits(text(form, "max_price") ?? "");
  const budget = int(form, "max_price");
  const t = await getTranslations("errors");
  const fields: Record<string, string> = {};
  if (form.has("weekly_hours") && (!/^\d{1,2}$/.test(hours) || Number(hours) < 2 || Number(hours) > 40)) {
    fields.weekly_hours = t("codes.invalid-time-budget");
  }
  const changeTarget = form.has("target") && (creating || target !== "current");
  if (changeTarget && (!/^\d{2}$/.test(target) || Number(target) < 50 || Number(target) > 90)) {
    fields.target_readiness = t("invalidField");
  }
  if (price && (!WHOLE_NUMBER.test(price) || budget === undefined || budget > 1_000_000_000)) {
    fields.max_price = t("invalidCourseBudget");
  }
  if (Object.keys(fields).length) return { ok: false as const, error: { status: 422, title: t("invalid"), fields } };

  // Weekly replanning only edits hours. Never rebuild the target from its rounded display.
  const choices = form.has("reason")
    ? {
        reason: text(form, "reason") ?? null,
        ready_by: text(form, "ready_by") ?? null,
        learning: { language: text(form, "language") ?? null, max_price: budget ?? null, formats: list(form, "formats") },
      }
    : {};
  return {
    ok: true as const,
    data: {
      ...(hours ? { weekly_hours: Number(hours) } : {}),
      ...(changeTarget || creating ? { target_readiness: Number(target || "70") / 100 } : {}),
      ...choices,
    },
  };
}

/** The levels a person gave for the role's skills, then the goal itself. */
export async function createGoal(form: FormData): Promise<ActionResult> {
  const inputs = await goalInputs(form, true);
  if (!inputs.ok) return inputs;
  const skills = ratings(form);
  if (skills.length) {
    const rated = await send("POST", "/me/skills", { skills });
    if (!rated.ok) return rated;
  }
  const goal = await send<{ id: string }>("POST", "/goals", {
    role_id: text(form, "role_id"),
    ...inputs.data,
  });
  if (goal.ok && goal.data) await go(`/goals/${goal.data.id}`);
  return goal;
}

export async function updateGoal(form: FormData): Promise<ActionResult> {
  const inputs = await goalInputs(form, false);
  if (!inputs.ok) return inputs;
  return send("PATCH", `/goals/${pathId(form, "goal_id")}`, inputs.data);
}

export async function setGoalStatus(form: FormData): Promise<ActionResult> {
  return send("PATCH", `/goals/${pathId(form, "goal_id")}`, { status: text(form, "status") });
}

export async function deleteGoal(form: FormData): Promise<ActionResult> {
  const result = await send("DELETE", `/goals/${pathId(form, "goal_id")}`);
  if (result.ok) await go("/goals");
  return result;
}

export async function rateSkill(form: FormData): Promise<ActionResult> {
  const url = text(form, "evidence_url");
  return send("POST", "/me/skills", {
    skills: [{ skill_id: text(form, "skill_id"), level: int(form, "level"), ...(url ? { evidence_url: url } : {}) }],
  });
}

export async function replaceProjectLink(form: FormData): Promise<ActionResult> {
  return send("PUT", `/me/evidence/${pathId(form, "entry_id")}/link`, {
    version: int(form, "version"),
    url: text(form, "url"),
  });
}

export async function removeSkill(form: FormData): Promise<ActionResult> {
  return send("DELETE", `/me/skills/${pathId(form, "skill_id")}`);
}

export async function importSkills(): Promise<ActionResult<{ suggestions: SkillSuggestion[]; unmatched: string[] }>> {
  return send("POST", "/me/skills/import-profile");
}

// ---- roadmaps

/** Null is an intentional blank. Invalid input must never trigger a default or a partial save. */
function duration(form: FormData, name: string, max: number): number | null | undefined {
  const raw = text(form, name);
  if (raw === undefined) return null;
  if (!WHOLE_NUMBER.test(toLatinDigits(raw))) return undefined;
  const value = Number(latin(raw));
  return value >= 1 && value <= max ? value : undefined;
}

async function invalidPlanField(field: string, message: "invalidField" | "taskMinutes" | "weekLimit" | "milestoneHours" | "milestoneOrder") {
  const t = await getTranslations("errors");
  return { ok: false as const, error: { status: 422, title: t("invalid"), fields: { [field]: t(message) } } };
}

/** Making a roadmap takes a while: the page then follows the job in its address. */
export async function createRoadmap(form: FormData): Promise<ActionResult> {
  const goal = pathId(form, "goal_id");
  const weeks = duration(form, "max_weeks", 104);
  if (weeks === undefined) return invalidPlanField("max_weeks", "weekLimit");
  const job = await send<{ job_id: string }>("POST", "/roadmaps", {
    goal_id: goal,
    mode: flag(form, "ai") ? "full" : "simple",
    options: {
      include_practice_projects: flag(form, "projects"),
      language_preference: text(form, "language"),
      ...(weeks === null ? {} : { max_weeks: weeks }),
    },
  });
  if (job.ok && job.data) await go(`/goals/${goal}/roadmaps?job=${job.data.job_id}`);
  return job;
}

export async function activateRoadmap(form: FormData): Promise<ActionResult> {
  return send("POST", `/roadmaps/${pathId(form, "roadmap_id")}/activate`);
}

const milestone = (form: FormData) => `/roadmaps/${pathId(form, "roadmap_id")}/milestones/${pathId(form, "milestone_id")}`;

export async function setMilestoneStatus(form: FormData): Promise<ActionResult> {
  return send("PUT", milestone(form), { status: text(form, "status") });
}

export async function editMilestone(form: FormData): Promise<ActionResult> {
  const title = text(form, "title");
  const description = text(form, "description");
  if (!title) return invalidPlanField("title", "invalidField");
  if (!description) return invalidPlanField("description", "invalidField");
  const maxStoredHours = 2_147_483_647; // PostgreSQL integer columns
  const min = duration(form, "estimated_hours_min", maxStoredHours);
  const max = duration(form, "estimated_hours_max", maxStoredHours);
  if (min == null) return invalidPlanField("estimated_hours_min", "milestoneHours");
  if (max == null) return invalidPlanField("estimated_hours_max", "milestoneHours");
  if (max < min) return invalidPlanField("estimated_hours_max", "milestoneOrder");
  return send("PUT", milestone(form), {
    title,
    description,
    estimated_hours_min: min,
    estimated_hours_max: max,
  });
}

export async function completeMilestone(form: FormData): Promise<ActionResult> {
  return send("POST", `${milestone(form)}/complete`, { project_url: text(form, "project_url") ?? null });
}

export async function moveMilestone(form: FormData): Promise<ActionResult> {
  return send("POST", `/roadmaps/${pathId(form, "roadmap_id")}/milestones/swap`, {
    from_sequence_order: int(form, "from"),
    to_sequence_order: int(form, "to"),
  });
}

// ---- the week

const week = (form: FormData) => `/weekly-plans/${pathId(form, "year")}/${pathId(form, "week")}`;
const ofGoal = (form: FormData) => `?goal_id=${pathId(form, "goal_id")}`;

export async function finishTask(form: FormData): Promise<ActionResult> {
  const minutes = duration(form, "actual_minutes", 6000);
  if (minutes === undefined) return invalidPlanField("actual_minutes", "taskMinutes");
  return send("POST", `${week(form)}/tasks/${pathId(form, "task_id")}/complete`, {
    status: text(form, "status") ?? "completed",
    alternative_resource_id: text(form, "alternative_resource_id") ?? null,
    actual_minutes: minutes,
    note: text(form, "note") ?? null,
  });
}

export async function addTask(form: FormData): Promise<ActionResult> {
  return send("POST", `${week(form)}/tasks${ofGoal(form)}`, {
    title: text(form, "title") ?? null,
    library_item_id: text(form, "library_item_id") ?? null,
    estimated_hours: Number(text(form, "estimated_hours") ?? 1),
    ...(text(form, "day") ? { day: int(form, "day") } : {}),
    ...(flag(form, "important") ? { important: true } : {}),
    ...(text(form, "url") ? { url: text(form, "url") } : {}),
  });
}

/** A course of the list as a task of the present week, for the goal the person follows. */
export async function studyThisWeek(form: FormData): Promise<ActionResult> {
  const id = pathId(form, "resource_id");
  const { year, week: number } = thisWeek();
  return send("POST", `/weekly-plans/${year}/${number}/tasks`, {
    title: (text(form, "title") ?? "").slice(0, 255),
    estimated_hours: 1,
    url: `${env().APP_URL.replace(/\/$/, "")}/resources/${id}`,
  });
}

export async function arrangeTask(form: FormData): Promise<ActionResult> {
  return send("PATCH", `${week(form)}/tasks/${pathId(form, "task_id")}`, { day: int(form, "day") ?? null, important: flag(form, "important") });
}

export async function moveTask(form: FormData): Promise<ActionResult> {
  return send("POST", `${week(form)}/tasks/${pathId(form, "task_id")}/next-week`);
}

export async function removeTask(form: FormData): Promise<ActionResult> {
  return send("DELETE", `${week(form)}/tasks/${pathId(form, "task_id")}`);
}

export async function stopRoadmap(form: FormData): Promise<ActionResult> {
  return send("POST", `/jobs/${pathId(form, "job_id")}/cancel`);
}

/** The browser already removed titles, people and places from the file; only times arrive here. */
export async function checkCalendar(form: FormData): Promise<ActionResult<CalendarWeek[]>> {
  return send("POST", `/goals/${pathId(form, "goal_id")}/plan-changes/calendar`, {
    ics: text(form, "ics") ?? "",
    weekdays: list(form, "weekdays").map(Number),
    start: text(form, "start"),
    end: text(form, "end"),
  });
}

export async function decideChange(form: FormData): Promise<ActionResult> {
  return send("POST", `/plan-changes/${pathId(form, "change_id")}/decision`, { accept: flag(form, "accept") });
}

export async function setBusy(form: FormData): Promise<ActionResult> {
  return send("POST", `${week(form)}/busy${ofGoal(form)}`, {
    capacity_percentage: int(form, "capacity_percentage"),
    reason: text(form, "reason"),
    start_date: text(form, "start_date") ?? null,
    end_date: text(form, "end_date") ?? null,
  });
}

export async function reflect(form: FormData): Promise<ActionResult> {
  return send("POST", `${week(form)}/reflection${ofGoal(form)}`, {
    reflection_difficulty: text(form, "reflection_difficulty"),
    reflection_note: text(form, "reflection_note") ?? null,
  });
}

// ---- courses and exercises of a step

const step = (form: FormData) => `/milestones/${pathId(form, "milestone_id")}`;

export async function chooseCourse(form: FormData): Promise<ActionResult> {
  const result = await send("POST", `${step(form)}/courses`, {
    resource_id: text(form, "resource_id"),
    instead_of: text(form, "instead_of") ?? null,
  });
  if (result.ok) await go(`/roadmaps/${pathId(form, "roadmap_id")}/${pathId(form, "milestone_id")}`);
  return result;
}

export async function takeCourseOut(form: FormData): Promise<ActionResult> {
  const result = await send("DELETE", `${step(form)}/courses/${pathId(form, "resource_id")}`);
  if (result.ok) await go(`/roadmaps/${pathId(form, "roadmap_id")}/${pathId(form, "milestone_id")}`);
  return result;
}

export async function addExercise(form: FormData): Promise<ActionResult> {
  return send("POST", `${step(form)}/exercises`, { exercise_id: text(form, "exercise_id") });
}

export async function markExercise(form: FormData): Promise<ActionResult> {
  return send("PATCH", `${step(form)}/exercises/${pathId(form, "exercise_id")}`, { done: flag(form, "done") });
}

export async function removeExercise(form: FormData): Promise<ActionResult> {
  return send("DELETE", `${step(form)}/exercises/${pathId(form, "exercise_id")}`);
}

export async function switchSource(form: FormData): Promise<ActionResult> {
  return send("PUT", `/ops/sources/${pathId(form, "key")}`, { enabled: flag(form, "enabled") });
}

// ---- resources

/** Follows a course of the catalogue in the person's own library, where its progress and notes are kept. */
export async function startCourse(form: FormData): Promise<ActionResult> {
  const item = await send<{ id: string }>("POST", "/me/library/start", { resource_id: text(form, "resource_id") });
  if (item.ok && item.data) await go(`/saved/${item.data.id}`);
  return item;
}

export async function readLink(form: FormData): Promise<ActionResult<LinkFacts>> {
  return send<LinkFacts>("POST", "/me/library/read-link", { url: text(form, "url") });
}

export async function saveCertificate(form: FormData): Promise<ActionResult> {
  return send("PATCH", `/me/library/${pathId(form, "item_id")}`, { certificate_url: text(form, "certificate_url") ?? null });
}

export async function saveResource(form: FormData): Promise<ActionResult> {
  return send("POST", `/resources/${pathId(form, "resource_id")}/save`, { is_saved: flag(form, "is_saved") });
}

export async function rateResource(form: FormData): Promise<ActionResult> {
  return send("POST", `/resources/${pathId(form, "resource_id")}/rate`, { rating: int(form, "rating") });
}

export async function reportResource(form: FormData): Promise<ActionResult> {
  return send("POST", `/resources/${pathId(form, "resource_id")}/report-broken`, { reason: text(form, "reason") ?? null });
}

export async function keepSearch(form: FormData): Promise<ActionResult> {
  return send("POST", "/me/library/searches", { name: text(form, "name") ?? "", query: text(form, "query") ?? "" });
}

export async function forgetSearch(form: FormData): Promise<ActionResult> {
  return send("DELETE", `/me/library/searches/${pathId(form, "search_id")}`);
}

/** What the person wrote about something of their own; an empty box clears the field. */
const libraryItem = (form: FormData) => ({
  title: text(form, "title") ?? "",
  author: text(form, "author") ?? null,
  url: text(form, "url") ?? null,
  format: text(form, "format"),
});

export async function addLibraryItem(form: FormData): Promise<ActionResult> {
  return send("POST", "/me/library", libraryItem(form));
}

export async function updateLibraryItem(form: FormData): Promise<ActionResult> {
  return send("PATCH", `/me/library/${pathId(form, "item_id")}`, libraryItem(form));
}

export async function saveLibraryNotes(form: FormData): Promise<ActionResult> {
  return send("PATCH", `/me/library/${pathId(form, "item_id")}`, { progress: int(form, "progress"), notes: text(form, "notes") ?? null });
}

export async function removeLibraryItem(form: FormData): Promise<ActionResult> {
  const result = await send("DELETE", `/me/library/${pathId(form, "item_id")}`);
  if (result.ok) await go("/saved?view=own");
  return result;
}

// ---- cohorts

export async function joinCohort(form: FormData): Promise<ActionResult> {
  const result = await send("POST", "/org/join", {
    code: text(form, "code") ?? "",
    share_level: "aggregate_only",
  });
  if (result.ok) await go("/cohorts");
  return result;
}

export async function setSharing(form: FormData): Promise<ActionResult> {
  return send("PATCH", `/me/cohorts/${pathId(form, "cohort_id")}`, { share_level: text(form, "share_level") });
}

export async function leaveCohort(form: FormData): Promise<ActionResult> {
  return send("DELETE", `/me/cohorts/${pathId(form, "cohort_id")}`);
}

export async function createCohort(form: FormData): Promise<ActionResult<{ id: string; name: string; join_code: string }>> {
  return forOrg("POST", "/org/cohorts", {
    name: text(form, "name") ?? "",
    role_id: text(form, "role_id") ?? null,
    capacity: int(form, "capacity"),
    valid_days: int(form, "valid_days"),
  });
}

export async function closeCohort(form: FormData): Promise<ActionResult> {
  return forOrg("POST", `/org/cohorts/${pathId(form, "cohort_id")}/close`);
}

// ---- reminders and account

export async function saveReminders(form: FormData): Promise<ActionResult> {
  const reminder = (name: string) => ({
    [`${name}_enabled`]: flag(form, `${name}_enabled`),
    [`${name}_weekday`]: int(form, `${name}_weekday`),
    [`${name}_time`]: text(form, `${name}_time`),
  });
  return send("PUT", "/me/settings/notifications", {
    channel: text(form, "channel"),
    sms_enabled: text(form, "channel") === "sms",
    locale: text(form, "locale"),
    quiet_hours_start: text(form, "quiet_hours_start"),
    quiet_hours_end: text(form, "quiet_hours_end"),
    ...reminder("weekly_plan"),
    ...reminder("midweek"),
    ...reminder("summary"),
  });
}

export async function pauseReminders(form: FormData): Promise<ActionResult> {
  return send("POST", `/me/settings/notifications/${flag(form, "pause") ? "pause" : "resume"}`);
}

/** The address is returned once and shown by the button that asked for it. */
export async function createCalendarFeed(): Promise<ActionResult<{ url: string }>> {
  return send("POST", "/me/calendar-feed");
}

export async function removeCalendarFeed(): Promise<ActionResult> {
  return send("DELETE", "/me/calendar-feed");
}

export async function setConnection(form: FormData): Promise<ActionResult> {
  return send("PUT", `/me/connections/${pathId(form, "kind")}`, { enabled: flag(form, "enabled") });
}

export async function chooseWorkspace(form: FormData): Promise<ActionResult> {
  const org = pathId(form, "org_id");
  const me = await getMe();
  if (!me?.orgs.some((o) => o.id === org)) throw new Error("Not a member of this workspace");
  (await cookies()).set(ORG_COOKIE, org, {
    httpOnly: true,
    secure: env().APP_URL.startsWith("https://"),
    sameSite: "lax",
    path: "/",
    maxAge: 365 * 86400,
  });
  return { ok: true };
}

export async function deleteMyData(): Promise<ActionResult> {
  return send("DELETE", "/me");
}

// ---- staff

export async function resolveReport(form: FormData): Promise<ActionResult> {
  return send("POST", `/ops/reports/broken-links/${pathId(form, "report_id")}/resolve`, {
    action: text(form, "action"),
    new_url: text(form, "new_url") ?? null,
    resolution_notes: text(form, "resolution_notes") ?? "",
  });
}

export async function runAudit(): Promise<ActionResult> {
  return send("POST", "/ops/audits/run");
}

export async function recomputeDemand(form: FormData): Promise<ActionResult> {
  return send("POST", `/ops/demand/${pathId(form, "role_id")}/recompute`);
}

// ---- projects, cards and months

/** `step_<id>` boxes and `check_<criterion>` answers of a project's form. */
export async function saveProject(form: FormData): Promise<ActionResult> {
  const named = (prefix: string) => [...form.keys()].filter((name) => name.startsWith(prefix));
  return send("PUT", `/practice-projects/${pathId(form, "project_id")}`, {
    done: named("step_").filter((name) => flag(form, name)).map((name) => name.slice(5)),
    self_check: Object.fromEntries(named("check_").map((name) => [name.slice(6), int(form, name) ?? 0])),
    result_url: text(form, "result_url") ?? null,
  });
}

export async function addCard(form: FormData): Promise<ActionResult> {
  return send("POST", `/me/library/${pathId(form, "item_id")}/cards`, {
    question: text(form, "question"),
    answer: text(form, "answer"),
    quote: text(form, "quote") ?? null,
    made_by: text(form, "made_by") ?? "person",
  });
}

export async function draftCards(form: FormData): Promise<ActionResult<CardDraft[]>> {
  return send<CardDraft[]>("POST", `/me/library/${pathId(form, "item_id")}/cards/draft`, undefined, SLOW);
}

export async function answerCard(form: FormData): Promise<ActionResult> {
  return send("POST", `/me/cards/${pathId(form, "card_id")}/answer`, { known: flag(form, "known") });
}

export async function removeCard(form: FormData): Promise<ActionResult> {
  return send("DELETE", `/me/cards/${pathId(form, "card_id")}`);
}

export async function shareMonth(form: FormData): Promise<ActionResult<{ token: string }>> {
  return send<{ token: string }>("POST", `/me/months/${pathId(form, "year")}/${pathId(form, "month")}/share`, {
    parts: list(form, "parts"),
    name: text(form, "name") ?? null,
    note: text(form, "note") ?? null,
  });
}

export async function stopSharingMonth(form: FormData): Promise<ActionResult> {
  return send("DELETE", `/me/months/${pathId(form, "year")}/${pathId(form, "month")}/share`);
}

// ---- study groups

type StudyGroupCode = { id: string; code: string };

export async function createStudyGroup(form: FormData): Promise<ActionResult<StudyGroupCode>> {
  return send<StudyGroupCode>("POST", "/me/study-groups", { name: text(form, "name") });
}

export async function joinStudyGroup(form: FormData): Promise<ActionResult> {
  return send("POST", "/me/study-groups/join", { code: text(form, "code") });
}

export async function renewGroupCode(form: FormData): Promise<ActionResult<StudyGroupCode>> {
  return send<StudyGroupCode>("POST", `/me/study-groups/${pathId(form, "group_id")}/code`);
}

export async function addTopic(form: FormData): Promise<ActionResult> {
  return send("POST", `/me/study-groups/${pathId(form, "group_id")}/topics`, {
    title: text(form, "title"),
    due_on: text(form, "due_on"),
    url: text(form, "url") ?? null,
  });
}

export async function removeTopic(form: FormData): Promise<ActionResult> {
  return send("DELETE", `/me/study-groups/${pathId(form, "group_id")}/topics/${pathId(form, "topic_id")}`);
}

export async function leaveStudyGroup(form: FormData): Promise<ActionResult> {
  return send("DELETE", `/me/study-groups/${pathId(form, "group_id")}/membership`);
}
