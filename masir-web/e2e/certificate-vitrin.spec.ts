import { expect, type Page, test } from "@playwright/test";
import { toLatinDigits } from "@resana/ui/format";
import en from "../src/i18n/messages/en.json" with { type: "json" };
import fa from "../src/i18n/messages/fa.json" with { type: "json" };
import { agree, button, CORE, newPerson, plannedPerson, submit } from "./support";

// Uses two private products in one browser. The course address is never fetched.
test.skip(process.env.MASIR_VITRIN_TEST !== "1", "Requires the paired local stacks and private mail sink");

async function checkGapEstimates(page: Page) {
  const hours = (n: number) => fa.gaps.hoursValue.replace("{n}", n.toLocaleString("fa-IR"));
  const gaps = page.locator('main details:has(input[name="skill_id"])');
  const count = await gaps.count();
  expect(count).toBeGreaterThan(0);
  let total = 0;
  for (const gap of await gaps.all()) {
    const summary = gap.locator("summary");
    const mark = await summary.locator('[role="img"]').getAttribute("aria-label");
    const levels = toLatinDigits(mark ?? "").match(/\d+/g)?.map(Number);
    if (!levels || levels.length !== 2) throw new Error("Missing current and required levels");
    const actual = levels[0]!;
    const needed = levels[1]!;
    await expect(gap.locator('input[name="level"]:checked')).toHaveValue(String(actual));
    expect(needed).toBeGreaterThan(actual);
    const estimate = (needed - actual) * 20;
    await expect(summary.getByText(hours(estimate), { exact: true })).toBeVisible();
    total += estimate;
  }
  const fact = (name: string) => page.locator("main dl > div").filter({ hasText: name }).locator("dd");
  await expect(fact(fa.gaps.hours)).toHaveText(hours(total));
  await expect(fact(fa.gaps.gapCount)).toHaveText(count.toLocaleString("fa-IR"));
}

async function startPlannedCourse(page: Page, goal: string, milestone: string) {
  await page.goto(milestone);
  const resources = await page.locator('main a[href^="/resources/"]').evaluateAll((nodes) => nodes.map((a) => a.getAttribute("href")));
  expect(resources.length).toBeGreaterThan(0);
  await page.goto(`${goal}/gaps`);
  await checkGapEstimates(page);
  const gaps = await page.locator('main a[href^="/resources?skill_id="]').evaluateAll((nodes) => nodes.map((a) => a.getAttribute("href")));
  let selected: string | null = null;
  for (const gap of gaps) {
    if (!gap || !/^\/resources\?skill_id=[0-9a-f-]{36}$/.test(gap)) continue;
    await page.goto(gap);
    const links = await page.locator('main a[href^="/resources/"]').evaluateAll((nodes) => nodes.map((a) => a.getAttribute("href")));
    selected = links.find((link) => link && /^\/resources\/[0-9a-f-]{36}$/.test(link) && resources.includes(link)) ?? null;
    if (selected) break;
  }
  if (!selected) throw new Error("No catalogue resource was offered both for a gap and for this milestone");
  await page.locator(`main a[href="${selected}"]`).first().click();
  await expect(button(page, fa.resources.start)).toBeVisible();
  const title = (await page.getByRole("heading", { level: 1 }).innerText()).trim();
  expect(title.length).toBeGreaterThan(1);
  await button(page, fa.resources.start).click();
  await page.waitForURL(/\/saved\/[0-9a-f-]{36}$/);
  const item = page.url();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(title);
  await expect(page.locator(`main a[href="${selected}"]:visible`)).toHaveCount(1);
  await page.goto("/reminders");
  await page.locator('[name="channel"]').selectOption("in_app");
  await page.locator('[name="weekly_plan_time"]').selectOption("09:30");
  await submit(page, "channel");
  await expect(page.getByText(fa.common.saved).first()).toBeVisible();
  await page.reload();
  await expect(page.locator('[name="channel"]')).toHaveValue("in_app");
  await expect(page.locator('[name="weekly_plan_time"]')).toHaveValue("09:30");
  await button(page, fa.reminders.pause).click();
  await expect(page.getByText(fa.reminders.paused).first()).toBeVisible();
  await page.goto(item);
  return title;
}

async function finishPlannedGoal(page: Page, goal: string) {
  await page.goto(goal);
  await button(page, fa.goal.pause).click();
  await expect(button(page, fa.goal.resume)).toBeVisible();
  await page.reload();
  await button(page, fa.goal.resume).press("Enter");
  await expect(button(page, fa.goal.pause)).toBeVisible();
  await button(page, fa.goal.achieve).click();
  await page.getByRole("alertdialog").press("Escape");
  await expect(button(page, fa.goal.pause)).toBeVisible();
  await agree(page, button(page, fa.goal.achieve));
  await expect(button(page, fa.goal.achieve)).toHaveCount(0);
  await page.reload();
  await expect(button(page, fa.goal.achieve)).toHaveCount(0);
  await expect(button(page, fa.goal.resume)).toBeVisible();
}

for (const [lang, fromPlan] of [["en", false], ["fa", false], ["fa", true]] as const) {
  test(`adding a ${fromPlan ? "planned" : "personal"} certificate in Vitrin is a separate decision in ${lang}`, async ({ browser, baseURL }) => {
    test.setTimeout(fromPlan ? 200_000 : 90_000);
    expect(CORE).toBe("http://localhost:8080");
    expect(baseURL).toBe("http://localhost:3350");
    expect(new URL(process.env.MAILPIT_URL!).hostname).toMatch(/^(?:localhost|127\.0\.0\.1)$/);
    const vitrin = "http://localhost:3320";
    const prefix = lang === "en" ? "/en" : "";
    const destination = vitrin + prefix + "/facts";
    const { saved, together } = lang === "en" ? en : fa;
    let course = lang === "en" ? "Writing accessible web forms" : "طراحی فرم‌های دسترس‌پذیر";
    const school = lang === "en" ? "Oak Academy" : "آموزشگاه سرو";
    const proof = "https://courses.example/certificates/autumn";
    const plan = fromPlan ? await plannedPerson(browser, "Dara Example") : null;
    const page = plan?.person ?? await newPerson(browser, "Dana Example", "/saved");
    const requests: string[] = [];
    let sharedDetails = false;
    try {
      await page.route("**/*", async (route) => {
        const request = route.request();
        const url = new URL(request.url());
        if (![CORE, baseURL, vitrin].includes(url.origin)) return route.abort();
        if (url.origin === vitrin) {
          requests.push(request.method());
          if (request.isNavigationRequest()) {
            const referrer = request.headers().referer ?? "";
            sharedDetails ||= referrer.includes("/saved/") || request.url().includes("autumn");
          }
        }
        return route.continue();
      });
      if (plan) {
        course = await startPlannedCourse(page, plan.goal, plan.milestone);
      } else {
        await page.goto(prefix + "/saved?view=own");
        await page.locator("summary", { hasText: saved.add }).click();
        await page.locator('[name="title"]').fill(course);
        await page.locator('[name="author"]').fill(school);
        await page.locator('form:has([name="author"]) select[name="format"]').selectOption("interactive");
        await submit(page, "author");
        await page.getByRole("link", { name: course }).click();
      }
      const progress = page.locator('[name="progress"]');
      const certificate = page.locator('input[name="certificate_url"]');
      await expect(progress).toBeVisible();
      const back = page.url();
      await expect(certificate).toHaveCount(0);
      await progress.selectOption("100");
      await submit(page, "progress");
      await certificate.fill(proof);
      await submit(page, "certificate_url");
      const open = page.getByRole("link", { name: together.vitrin, exact: true });
      await expect(open).toBeVisible();
      await page.reload();
      await expect(certificate).toHaveValue(proof);
      await expect(page.getByText(together.certificateBody)).toBeVisible();
      await expect(open).toHaveAttribute("href", destination);
      expect(requests).toEqual([]);
      await open.focus();
      await open.press("Enter");
      await page.waitForURL(destination);
      await expect(page.locator("html")).toHaveAttribute("lang", lang);
      const add = page.getByRole("button", { name: lang === "en" ? "Add a fact" : "افزودن سابقه", exact: true });
      await expect(add).toBeVisible();
      expect(sharedDetails).toBe(false);
      await expect(page.getByText(course)).toHaveCount(0);
      await expect(page.getByText(school)).toHaveCount(0);
      await add.click();
      const dialog = page.getByRole("dialog");
      await dialog.locator('[name="type"]').selectOption("certificate");
      await expect(dialog.locator('[name="name"]')).toHaveValue("");
      await expect(dialog.locator('[name="issuer"]')).toHaveValue("");
      expect(requests.every((method) => method === "GET" || method === "HEAD")).toBe(true);
      await dialog.locator('[name="name"]').fill(course);
      await dialog.locator('[name="issuer"]').fill(school);
      await dialog.locator('button[type="submit"]').click();
      await expect(dialog).toBeHidden();
      await page.reload();
      await expect(page.locator("main li").filter({ hasText: course }).filter({ hasText: school })).toHaveCount(1);
      await expect(page.locator('a[href*="courses.example"]')).toHaveCount(0);
      await page.goto(back);
      await progress.selectOption("40");
      await submit(page, "progress");
      await expect(certificate).toHaveCount(0);
      await page.reload();
      await expect(progress).toHaveValue("40");
      await expect(open).toHaveCount(0);
      await page.goto(destination);
      await expect(page.locator("main li").filter({ hasText: course }).filter({ hasText: school })).toHaveCount(1);
      if (plan) await finishPlannedGoal(page, plan.goal);
    } finally {
      await page.context().close();
    }
  });
}
