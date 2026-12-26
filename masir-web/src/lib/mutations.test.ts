import { beforeEach, describe, expect, it, vi } from "vitest";
import { translator } from "@/test/intl";

const { call, set, getMe } = vi.hoisted(() => ({ call: vi.fn(), set: vi.fn(), getMe: vi.fn() }));
vi.mock("next/cache", () => ({ refresh: vi.fn() }));
vi.mock("next/headers", () => ({ cookies: async () => ({ set }) }));
vi.mock("next/navigation", () => ({
  redirect: (to: string) => {
    throw new Error(`redirect ${to}`);
  },
}));
vi.mock("next-intl/server", () => ({ getLocale: async () => "en", getTranslations: async (name: string) => translator(name) }));
vi.mock("@/i18n/navigation", () => ({ getPathname: ({ href, locale }: { href: string; locale: string }) => `/${locale}${href}` }));
vi.mock("./api/raw", () => ({ call }));
vi.mock("./session", () => ({ getMe }));
vi.mock("./api/client", () => ({ isProblem: () => false, problemCode: () => undefined }));

import * as act from "./mutations";

const form = (fields: Record<string, string | string[]>) => {
  const data = new FormData();
  for (const [name, value] of Object.entries(fields)) for (const one of [value].flat()) data.append(name, one);
  return data;
};
const answers = (status = 200, data: unknown = {}) => call.mockResolvedValue({ data, response: new Response(null, { status }) });
/** The one request an action made: method, path and body. */
const sent = () => {
  const [method, path, options] = call.mock.lastCall!;
  return [method, path.replace("/api/v1", ""), options.body];
};

beforeEach(() => {
  vi.clearAllMocks();
  answers();
  getMe.mockResolvedValue({ org_id: "org_1", orgs: [{ id: "org_1" }] });
});

const week = { year: "1405", week: "40", goal_id: "g1" };
const step = { roadmap_id: "r1", milestone_id: "m1" };

describe("what an action asks the API for", () => {
  it.each<[string, (data: FormData) => Promise<unknown>, Record<string, string | string[]>, unknown[]]>([
    ["goal hours in Persian digits", act.updateGoal, { goal_id: "g1", weekly_hours: "۱۲", target: "80" }, ["PATCH", "/goals/g1", { weekly_hours: 12, target_readiness: 0.8 }]],
    [
      "why, by when and which courses",
      act.updateGoal,
      { goal_id: "g1", weekly_hours: "5", target: "70", reason: " A new job ", ready_by: "2027-06-01", language: "fa", max_price: "۵۰۰۰۰۰", formats: ["video", "book"] },
      [
        "PATCH",
        "/goals/g1",
        { weekly_hours: 5, target_readiness: 0.7, reason: "A new job", ready_by: "2027-06-01", learning: { language: "fa", max_price: 500000, formats: ["video", "book"] } },
      ],
    ],
    [
      "the same emptied again",
      act.updateGoal,
      { goal_id: "g1", weekly_hours: "5", target: "70", reason: "", ready_by: "", language: "", max_price: "" },
      ["PATCH", "/goals/g1", { weekly_hours: 5, target_readiness: 0.7, reason: null, ready_by: null, learning: { language: null, max_price: null, formats: [] } }],
    ],
    ["a day for a task", act.arrangeTask, { ...week, task_id: "t1", day: "2", important: "true" }, ["PATCH", "/weekly-plans/1405/40/tasks/t1", { day: 2, important: true }]],
    ["a task without a day", act.arrangeTask, { ...week, task_id: "t1", day: "", important: "false" }, ["PATCH", "/weekly-plans/1405/40/tasks/t1", { day: null, important: false }]],
    ["a task for next week", act.moveTask, { ...week, task_id: "t1" }, ["POST", "/weekly-plans/1405/40/tasks/t1/next-week", undefined]],
    ["a kept search", act.keepSearch, { name: "SQL", query: "q=sql" }, ["POST", "/me/library/searches", { name: "SQL", query: "q=sql" }]],
    ["a forgotten search", act.forgetSearch, { search_id: "s1" }, ["DELETE", "/me/library/searches/s1", undefined]],
    ["goal status", act.setGoalStatus, { goal_id: "g1", status: "paused" }, ["PATCH", "/goals/g1", { status: "paused" }]],
    ["replacing a project link", act.replaceProjectLink, { entry_id: "r1", version: "3", url: "https://project.test/work" },
      ["PUT", "/me/evidence/r1/link", { version: 3, url: "https://project.test/work" }]],
    ["a level", act.rateSkill, { skill_id: "s1", level: "3" }, ["POST", "/me/skills", { skills: [{ skill_id: "s1", level: 3 }] }]],
    [
      "a level with a proof",
      act.rateSkill,
      { skill_id: "s1", level: "3", evidence_url: "https://a.ir" },
      ["POST", "/me/skills", { skills: [{ skill_id: "s1", level: 3, evidence_url: "https://a.ir" }] }],
    ],
    [
      "the work on a project",
      act.saveProject,
      { project_id: "p1", step_a: "on", step_b: "", check_works: "2", check_shown: "0", result_url: "https://a.ir" },
      ["PUT", "/practice-projects/p1", { done: ["a"], self_check: { works: 2, shown: 0 }, result_url: "https://a.ir" }],
    ],
    ["a card of my own", act.addCard, { item_id: "i", question: "q", answer: "a" }, ["POST", "/me/library/i/cards", { question: "q", answer: "a", quote: null, made_by: "person" }]],
    ["drafts of cards", act.draftCards, { item_id: "i" }, ["POST", "/me/library/i/cards/draft", undefined]],
    ["what I knew", act.answerCard, { card_id: "c", known: "true" }, ["POST", "/me/cards/c/answer", { known: true }]],
    ["a removed card", act.removeCard, { card_id: "c" }, ["DELETE", "/me/cards/c", undefined]],
    [
      "a shared month",
      act.shareMonth,
      { year: "1405", month: "10", parts: ["tasks", "finished"] },
      ["POST", "/me/months/1405/10/share", { parts: ["tasks", "finished"], name: null, note: null }],
    ],
    ["the end of sharing", act.stopSharingMonth, { year: "1405", month: "10" }, ["DELETE", "/me/months/1405/10/share", undefined]],
    ["a stopped roadmap", act.stopRoadmap, { job_id: "j" }, ["POST", "/jobs/j/cancel", undefined]],
    ["a study group", act.createStudyGroup, { name: "n" }, ["POST", "/me/study-groups", { name: "n" }]],
    ["a joined group", act.joinStudyGroup, { code: "AB" }, ["POST", "/me/study-groups/join", { code: "AB" }]],
    ["a new code", act.renewGroupCode, { group_id: "g" }, ["POST", "/me/study-groups/g/code", undefined]],
    ["a topic", act.addTopic, { group_id: "g", title: "t", due_on: "2027-01-02" }, ["POST", "/me/study-groups/g/topics", { title: "t", due_on: "2027-01-02", url: null }]],
    ["a removed topic", act.removeTopic, { group_id: "g", topic_id: "t" }, ["DELETE", "/me/study-groups/g/topics/t", undefined]],
    ["leaving a group", act.leaveStudyGroup, { group_id: "g" }, ["DELETE", "/me/study-groups/g/membership", undefined]],
    ["a removed skill", act.removeSkill, { skill_id: "s1" }, ["DELETE", "/me/skills/s1", undefined]],
    ["profile skills", act.importSkills, {}, ["POST", "/me/skills/import-profile", undefined]],
    ["the start of a roadmap", act.activateRoadmap, step, ["POST", "/roadmaps/r1/activate", undefined]],
    ["a milestone's status", act.setMilestoneStatus, { ...step, status: "skipped" }, ["PUT", "/roadmaps/r1/milestones/m1", { status: "skipped" }]],
    [
      "a milestone's text",
      act.editMilestone,
      { ...step, title: " A ", description: "B", estimated_hours_min: "5", estimated_hours_max: "۹" },
      ["PUT", "/roadmaps/r1/milestones/m1", { title: "A", description: "B", estimated_hours_min: 5, estimated_hours_max: 9 }],
    ],
    ["a finished milestone", act.completeMilestone, { ...step, project_url: "" }, ["POST", "/roadmaps/r1/milestones/m1/complete", { project_url: null }]],
    ["a new order", act.moveMilestone, { ...step, from: "0", to: "1" }, ["POST", "/roadmaps/r1/milestones/swap", { from_sequence_order: 0, to_sequence_order: 1 }]],
    [
      "a finished task",
      act.finishTask,
      { ...week, task_id: "t1", actual_minutes: "45" },
      ["POST", "/weekly-plans/1405/40/tasks/t1/complete", { status: "completed", alternative_resource_id: null, actual_minutes: 45, note: null }],
    ],
    ["an own task", act.addTask, { ...week, title: "x", estimated_hours: "1.5" }, ["POST", "/weekly-plans/1405/40/tasks?goal_id=g1", { title: "x", library_item_id: null, estimated_hours: 1.5 }]],
    ["a removed task", act.removeTask, { ...week, task_id: "t1" }, ["DELETE", "/weekly-plans/1405/40/tasks/t1", undefined]],
    [
      "a calendar",
      act.checkCalendar,
      { goal_id: "g1", ics: "BEGIN", weekdays: ["0", "2"], start: "18:00", end: "21:00" },
      ["POST", "/goals/g1/plan-changes/calendar", { ics: "BEGIN", weekdays: [0, 2], start: "18:00", end: "21:00" }],
    ],
    ["a refused change", act.decideChange, { change_id: "c1", accept: "false" }, ["POST", "/plan-changes/c1/decision", { accept: false }]],
    [
      "a busy week",
      act.setBusy,
      { ...week, capacity_percentage: "50", reason: "exams" },
      ["POST", "/weekly-plans/1405/40/busy?goal_id=g1", { capacity_percentage: 50, reason: "exams", start_date: null, end_date: null }],
    ],
    [
      "a reflection",
      act.reflect,
      { ...week, reflection_difficulty: "hard" },
      ["POST", "/weekly-plans/1405/40/reflection?goal_id=g1", { reflection_difficulty: "hard", reflection_note: null }],
    ],
    ["a saved resource", act.saveResource, { resource_id: "a", is_saved: "true" }, ["POST", "/resources/a/save", { is_saved: true }]],
    ["a rating", act.rateResource, { resource_id: "a", rating: "4" }, ["POST", "/resources/a/rate", { rating: 4 }]],
    ["a broken link", act.reportResource, { resource_id: "a" }, ["POST", "/resources/a/report-broken", { reason: null }]],
    ["an own book", act.addLibraryItem, { title: "B", format: "book" }, ["POST", "/me/library", { title: "B", author: null, url: null, format: "book" }]],
    ["a changed book", act.updateLibraryItem, { item_id: "i", title: "B", format: "text" }, ["PATCH", "/me/library/i", { title: "B", author: null, url: null, format: "text" }]],
    ["an exercise", act.addExercise, { ...step, exercise_id: "e" }, ["POST", "/milestones/m1/exercises", { exercise_id: "e" }]],
    ["a solved exercise", act.markExercise, { ...step, exercise_id: "e", done: "true" }, ["PATCH", "/milestones/m1/exercises/e", { done: true }]],
    ["no exercise", act.removeExercise, { ...step, exercise_id: "e" }, ["DELETE", "/milestones/m1/exercises/e", undefined]],
    ["a course site", act.switchSource, { key: "quera", enabled: "false" }, ["PUT", "/ops/sources/quera", { enabled: false }]],
    ["a pasted address", act.readLink, { url: "https://a.ir/c" }, ["POST", "/me/library/read-link", { url: "https://a.ir/c" }]],
    ["a certificate", act.saveCertificate, { item_id: "i", certificate_url: "https://a.ir/1" }, ["PATCH", "/me/library/i", { certificate_url: "https://a.ir/1" }]],
    ["no certificate", act.saveCertificate, { item_id: "i", certificate_url: "" }, ["PATCH", "/me/library/i", { certificate_url: null }]],
    ["notes", act.saveLibraryNotes, { item_id: "i", progress: "۴۰", notes: "n" }, ["PATCH", "/me/library/i", { progress: 40, notes: "n" }]],
    ["sharing", act.setSharing, { cohort_id: "c", share_level: "individual" }, ["PATCH", "/me/cohorts/c", { share_level: "individual" }]],
    ["leaving", act.leaveCohort, { cohort_id: "c" }, ["DELETE", "/me/cohorts/c", undefined]],
    ["a pause", act.pauseReminders, { pause: "true" }, ["POST", "/me/settings/notifications/pause", undefined]],
    ["the end of a pause", act.pauseReminders, {}, ["POST", "/me/settings/notifications/resume", undefined]],
    ["a calendar address", act.createCalendarFeed, {}, ["POST", "/me/calendar-feed", undefined]],
    ["no calendar address", act.removeCalendarFeed, {}, ["DELETE", "/me/calendar-feed", undefined]],
    ["a connection", act.setConnection, { kind: "tavan", enabled: "true" }, ["PUT", "/me/connections/tavan", { enabled: true }]],
    ["deletion", act.deleteMyData, {}, ["DELETE", "/me", undefined]],
    [
      "a settled report",
      act.resolveReport,
      { report_id: "x", action: "replace", new_url: "https://b.ir" },
      ["POST", "/ops/reports/broken-links/x/resolve", { action: "replace", new_url: "https://b.ir", resolution_notes: "" }],
    ],
    ["an audit", act.runAudit, {}, ["POST", "/ops/audits/run", undefined]],
    ["market figures", act.recomputeDemand, { role_id: "r" }, ["POST", "/ops/demand/r/recompute", undefined]],
  ])("%s", async (_, action, fields, expected) => {
    expect(await action(form(fields))).toMatchObject({ ok: true });
    expect(sent()).toEqual(expected);
  });

  it("waits longer than a page does for the cards a model writes", async () => {
    await act.draftCards(form({ item_id: "i" }));
    expect(call.mock.lastCall![2].timeout).toBeGreaterThan(95_000);
  });

  it("reminders keep each day and time apart", async () => {
    await act.saveReminders(form({ channel: "sms", locale: "fa", weekly_plan_enabled: "on", weekly_plan_weekday: "0", weekly_plan_time: "09:00" }));
    expect(sent()[2]).toMatchObject({ channel: "sms", sms_enabled: true, weekly_plan_enabled: true, weekly_plan_weekday: 0, weekly_plan_time: "09:00", midweek_enabled: false });
  });

  it("an organisation's call carries the organisation", async () => {
    await act.createCohort(form({ name: "الف", capacity: "۳۰", valid_days: "60" }));
    expect(call.mock.lastCall![2]).toEqual({ body: { name: "الف", role_id: null, capacity: 30, valid_days: 60 }, org: "org_1" });
    await act.closeCohort(form({ cohort_id: "c" }));
    expect(call.mock.lastCall!.slice(0, 2)).toEqual(["POST", "/api/v1/org/cohorts/c/close"]);
  });
});

describe("where an action leads", () => {
  it("rates the skills before it sets the goal, then opens it", async () => {
    answers(201, { id: "g9" });
    await expect(act.createGoal(form({ role_id: "r", weekly_hours: "10", level_s1: "2", level_s2: "" }))).rejects.toThrow("redirect /en/goals/g9");
    expect(call.mock.calls.map(([, path, options]) => [path, options.body])).toEqual([
      ["/api/v1/me/skills", { skills: [{ skill_id: "s1", level: 2 }] }],
      ["/api/v1/goals", { role_id: "r", weekly_hours: 10, target_readiness: 0.7 }],
    ]);
  });

  it("opens the course a person starts in their own library", async () => {
    answers(201, { id: "i9" });
    await expect(act.startCourse(form({ resource_id: "c" }))).rejects.toThrow("redirect /en/saved/i9");
    expect(sent()).toEqual(["POST", "/me/library/start", { resource_id: "c" }]);
  });

  it("sets no goal when the levels were refused", async () => {
    answers(500);
    expect(await act.createGoal(form({ role_id: "r", level_s1: "2" }))).toMatchObject({ ok: false });
    expect(call).toHaveBeenCalledOnce();
  });

  it("follows the job of a new roadmap", async () => {
    answers(202, { job_id: "j1" });
    await expect(act.createRoadmap(form({ goal_id: "g1", ai: "on", language: "fa", max_weeks: "۲۰" }))).rejects.toThrow("redirect /en/goals/g1/roadmaps?job=j1");
    expect(sent()[2]).toEqual({ goal_id: "g1", mode: "full", options: { include_practice_projects: false, language_preference: "fa", max_weeks: 20 } });
  });

  it.each([
    [act.deleteGoal, { goal_id: "g1" }, "/en/goals"],
    [act.removeLibraryItem, { item_id: "i" }, "/en/saved?view=own"],
    [act.chooseCourse, { ...step, resource_id: "c", instead_of: "o" }, "/en/roadmaps/r1/m1"],
    [act.takeCourseOut, { ...step, resource_id: "c" }, "/en/roadmaps/r1/m1"],
    [act.joinCohort, { code: "AB", share: "on" }, "/en/cohorts"],
  ] as const)("leaves the page only after success", async (action, fields, to) => {
    await expect(action(form(fields))).rejects.toThrow(`redirect ${to}`);
    answers(500);
    expect(await action(form(fields))).toMatchObject({ ok: false });
  });
});

describe("what an action refuses", () => {
  it("an id that would leave its path", async () => {
    await expect(act.removeSkill(form({ skill_id: "../me" }))).rejects.toThrow("Invalid skill_id");
    expect(call).not.toHaveBeenCalled();
  });

  it("a workspace of others", async () => {
    await expect(act.chooseWorkspace(form({ org_id: "org_2" }))).rejects.toThrow("Not a member");
    expect(await act.chooseWorkspace(form({ org_id: "org_1" }))).toEqual({ ok: true });
    expect(set).toHaveBeenCalledWith(expect.any(String), "org_1", expect.objectContaining({ httpOnly: true, sameSite: "lax" }));
  });
});
