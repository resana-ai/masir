import { expect, type Page, test } from "@playwright/test";
import fa from "../src/i18n/messages/fa.json" with { type: "json" };
import { agree, button, choose, faults, look, newPerson, picture, press, signIn, submit } from "./support";

/** From a goal to a finished milestone, on the real Core and API: one person, one story, and a member of staff. */
const { STAFF_EMAIL, STAFF_PASSWORD } = process.env;
const plannerOnly = process.env.MASIR_TEST_PLANNER_ONLY === "1";

let person: Page;
let goal = "";
let roadmap = "";
let worded = false;
let milestone = "";

test.describe.configure({ mode: "serial" });
test.afterAll(async () => {
  await person?.context().close();
});

test("a new person chooses a target role and rates their skills", async ({ browser }) => {
  person = await newPerson(browser, "سارا محمدی", "/goals");
  await expect(person.getByText(fa.goals.empty)).toBeVisible();
  await look(person, "fa-goals-empty");
  await picture(person, "fa-week-empty", "/week");
  await person.goto("/roles/backend-python-developer");
  await person.locator("main").getByRole("link", { name: fa.role.setGoal }).first().click();
  await expect(person.locator('[name="weekly_hours"]')).toBeVisible();
  const groups = person.locator('main fieldset:has(input[type="radio"][name^="level_"])');
  const count = await groups.count();
  expect(count).toBeGreaterThan(2);
  for (let i = 0; i < count; i++) await choose(groups.nth(i), [2, 1, 0][i % 3]!);
  await look(person, "fa-goal-new");
  await person.locator('[name="weekly_hours"]').fill("۹۹");
  await submit(person, "weekly_hours");
  await expect(person.locator('[name="weekly_hours"]')).toHaveAttribute("aria-invalid", "true");
  await person.locator('[name="weekly_hours"]').fill("۱۲");
  await submit(person, "weekly_hours");
  await person.waitForURL(/\/goals\/[0-9a-f-]{36}$/);
  goal = new URL(person.url()).pathname;
  await expect(person.getByText(fa.goal.now)).toBeVisible();
  await look(person, "fa-goal");
  await picture(person, "fa-goals", "/goals");
  await picture(person, "fa-gaps", `${goal}/gaps`);
});

test("the sign-in outlives the 15-minute session", async () => {
  const session = async () => (await person.context().cookies()).find((c) => c.name === "masir_session")?.value;
  const first = await session();
  await person.context().clearCookies({ name: "masir_session" });
  await person.goto("/goals");
  await expect(person).toHaveURL(/\/goals$/);
  expect(await session()).toBeTruthy();
  expect(await session()).not.toBe(first);
});

test("a roadmap is planned as a draft, and the person starts it", async () => {
  test.setTimeout(330_000);
  await person.goto(`${goal}/roadmaps`);
  const ai = person.getByLabel(fa.roadmaps.ai, { exact: true });
  if (plannerOnly) await expect(ai).not.toBeChecked();
  else await ai.check();
  await submit(person, "max_weeks");
  // A local plan can already be complete when the browser reaches the job page.
  await expect(person.getByText(fa.roadmaps.makingBody).or(person.getByText(fa.roadmaps.ready))).toBeVisible();
  await expect(person.getByText(fa.roadmaps.ready)).toBeVisible({ timeout: 300_000 });
  const silent = await person.getByText(fa.roadmaps.noAi).isVisible();
  await look(person, "fa-roadmaps");
  await person.getByRole("link", { name: fa.roadmaps.review }).click();
  await person.waitForURL(/\/roadmaps\/[0-9a-f-]{36}$/);
  roadmap = new URL(person.url()).pathname;
  await expect(person.getByText(fa.roadmap.draft)).toBeVisible();
  await look(person, "fa-roadmap-draft");
  await agree(person, button(person, fa.roadmap.start));
  await expect(person.getByText(fa.roadmap.draft)).toBeHidden();
  worded = await person.getByText(fa.roadmap.worded).isVisible();
  expect(worded).toBe(!plannerOnly && !silent); // only credit a model that actually answered
  if (plannerOnly) expect(silent).toBe(false); // opting out is different from a failed model call
  await picture(person, "fa-roadmap");
});

test("the first milestone is under way, and can be edited", async () => {
  milestone = (await person.locator(`main ol a[href^="${roadmap}/"]`).first().getAttribute("href"))!;
  await person.goto(milestone);
  // starting the roadmap already started its first milestone
  await expect(button(person, fa.milestone.begin)).toBeHidden();
  await person.locator("summary", { hasText: fa.milestone.edit }).click();
  await person.locator('[name="estimated_hours_max"]').fill("۲۰۰");
  await submit(person, "estimated_hours_max");
  await expect(person.getByText(fa.common.saved).first()).toBeVisible();
  await picture(person, "fa-milestone");
});

test("the week holds tasks that can be finished, skipped and lightened", async () => {
  await person.goto("/week");
  const finish = button(person, fa.week.finish).or(person.locator("main").getByRole("button", { name: /^انجام شد:/ }));
  await expect(finish.first()).toBeVisible();
  const open = await finish.count();
  await look(person, "fa-week");
  await person.locator("main li summary").first().click();
  await person.locator('[name="actual_minutes"]').first().fill("۹۰");
  const pressed = Date.now();
  await press(person.locator('[name="actual_minutes"]').first().locator("xpath=ancestor::form").locator('button[type="submit"]'));
  await expect(finish).toHaveCount(open - 1);
  if (process.env.TIMES) console.log(`time until the count is right: ${Date.now() - pressed} ms`);
  if (open > 1) {
    await person.locator("main li summary").first().click();
    await button(person, fa.week.skip).first().click();
    await expect(finish).toHaveCount(open - 2);
  }
  await person.locator('[name="reflection_note"]').fill("این هفته جلسه زیاد داشتم.");
  await submit(person, "reflection_note");
  await expect(person.getByText(fa.common.saved).first()).toBeVisible();
  await picture(person, "fa-week-done");
  await person.getByRole("link", { name: fa.week.following }).click();
  await person.waitForURL(/week=\d+/);
  await person.locator("summary", { hasText: fa.week.busy }).click();
  await person.locator('select[name="reason"]').selectOption({ index: 1 });
  await submit(person, "start_date");
  await expect(person.getByText(fa.week.busyPeriods)).toBeVisible();
  await look(person, "fa-week-busy");
});

test("the project of the milestone keeps its steps and link", async () => {
  await person.goto(milestone);
  const work = person.locator("form", { has: person.locator('[name="result_url"]') }).first();
  await work.getByRole("checkbox").first().check();
  await work.locator('[name="check_works"]').selectOption("2");
  await work.locator('[name="result_url"]').fill("https://example.com/fastapi-shop");
  await work.locator('button[type="submit"]').click();
  await expect(person.getByText(fa.common.saved).first()).toBeVisible();
  await person.reload();
  await expect(work.getByRole("checkbox").first()).toBeChecked();
  await expect(person.locator('[name="project_url"]')).toHaveValue("https://example.com/fastapi-shop");
  await look(person, "fa-project");
});

test("finishing the milestone raises the readiness", async () => {
  await person.goto(milestone);
  await person.locator('[name="project_url"]').fill("https://git.example.com/sara/api");
  await submit(person, "project_url");
  await expect(person.getByText(fa.milestone.finished)).toBeVisible();
  await picture(person, "fa-goal-progress", goal);
});

test("skills are searched, rated and removed", async () => {
  await person.goto("/skills");
  await person.getByRole("main").getByRole("searchbox").fill("git");
  await expect(person).toHaveURL(/q=git/);
  // a skill can be found by another of its names, so the title need not hold the word
  const found = person.getByRole("main").getByRole("search").locator("xpath=following::details").first();
  await found.locator("summary").click();
  await choose(found, 3);
  await found.locator('button[type="submit"]').click();
  await expect(person.getByText(fa.common.saved).first()).toBeVisible();
  await picture(person, "fa-skills", "/skills");
  const before = await person.locator("main section details").count();
  const first = person.locator("main section details").first();
  await first.locator("summary").click();
  await agree(person, first.getByRole("button", { name: fa.skills.remove }));
  await expect(person.locator("main section details")).toHaveCount(before - 1);
});

test("a resource is saved, rated and reported", async () => {
  await person.goto("/resources?language=en");
  const resource = (await person.locator('main a[href^="/resources/"]').first().getAttribute("href"))!;
  await person.goto(resource);
  await button(person, fa.resources.save).click();
  await expect(button(person, fa.resources.unsave)).toBeVisible();
  await submit(person, "rating");
  await expect(person.getByText(fa.resources.rateDone).first()).toBeVisible();
  await person.locator("summary", { hasText: fa.resources.report }).click();
  await person.locator('textarea[name="reason"]').fill("صفحه باز نمی‌شود.");
  await submit(person, "reason");
  await expect(person.getByText(fa.resources.reportDone).first()).toBeVisible();
  await picture(person, "fa-resource-mine");
  await picture(person, "fa-saved", "/saved");
  await expect(person.locator('main a[href^="/resources/"]').first()).toBeVisible();
});

test("staff settle the report and check the ranking", async ({ browser }) => {
  test.skip(!STAFF_EMAIL || !STAFF_PASSWORD, "needs a member of staff of Core");
  await person.goto("/staff");
  await expect(person.getByText(fa.errors.notFoundTitle).first()).toBeVisible();
  const staff = await signIn(browser, STAFF_EMAIL!, STAFF_PASSWORD!, "/staff");
  await expect(staff.locator("main details").first()).toBeVisible();
  await button(staff, fa.staff.runAudit).click();
  await expect(staff.getByText(fa.staff.auditDone).first()).toBeVisible();
  await picture(staff, "fa-staff");
  const report = staff.locator("main details").first();
  await report.locator("summary").click();
  await report.locator('[name="action"]').selectOption("dismiss");
  await report.locator('[name="resolution_notes"]').fill("لینک بررسی شد و باز می‌شود.");
  await report.locator('button[type="submit"]').click();
  await expect(staff.getByText(fa.staff.resolvedDone).first()).toBeVisible();
  await staff.context().close();
});

test("no page seen above has an accessibility fault, a script error or sideways scrolling", () => {
  expect(faults).toEqual([]);
});

test("the model of Resana Core worded the roadmap", () => {
  test.skip(plannerOnly, "the planner-only journey explicitly opts out of model calls");
  expect(worded).toBe(true); // read when the roadmap was opened; last, so that a busy model does not hide the other steps
});
