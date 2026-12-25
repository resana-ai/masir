import { expect, type Page, test } from "@playwright/test";
import fa from "../src/i18n/messages/fa.json" with { type: "json" };
import { faults, look, newPerson, signIn, submit } from "./support";

/** The course sites as they answer today: switched on by staff, read by the worker, found and compared by a person. */
const { STAFF_EMAIL, STAFF_PASSWORD } = process.env;
let person: Page;

test.describe.configure({ mode: "serial" });
test.skip(!STAFF_EMAIL || !STAFF_PASSWORD, "needs a member of staff of Core");
test.afterAll(async () => {
  await person?.context().close();
});

test("staff switch the sites on and the worker reads them", async ({ browser }) => {
  test.setTimeout(240_000);
  const staff = await signIn(browser, STAFF_EMAIL!, STAFF_PASSWORD!, "/staff");
  const row = (name: string) => staff.locator("main li").filter({ hasText: name });
  await expect(row("کورسرا").getByText(fa.staff.sourceClosed)).toBeVisible();
  for (const name of ["Microsoft Learn", "کوئرا", "مکتب"]) {
    const on = row(name).getByRole("button", { name: fa.staff.on, exact: true });
    if (!(await on.isVisible())) continue; // read in an earlier run
    await on.click();
    await staff.getByRole("alertdialog").getByRole("button").last().click();
    await expect(row(name).getByRole("button", { name: fa.staff.off, exact: true })).toBeVisible();
  }
  for (const name of ["Microsoft Learn", "کوئرا", "مکتب"])
    await expect(async () => {
      await staff.reload();
      await expect(row(name).getByText(new RegExp(`${fa.status.ok}|${fa.status.partial}`))).toBeVisible({ timeout: 1000 });
    }).toPass({ timeout: 200_000, intervals: [5000] });
  await look(staff, "fa-staff-sources");
  await staff.context().close();
});

test("a person finds courses and puts three side by side", async ({ browser }) => {
  person = await newPerson(browser, "نیلوفر اکبری", "/resources");
  await expect(person.getByText(fa.resources.sources)).toBeVisible();
  await look(person, "fa-resources-sites");
  await person.getByRole("main").getByRole("searchbox").fill("پایتون");
  await person.waitForURL(/q=/);
  await person.getByLabel(fa.resources.sort.best).selectOption("cheapest");
  await person.waitForURL(/sort=cheapest/);
  for (const n of [1, 2, 3]) {
    await person.locator("main li").getByRole("button", { pressed: false }).nth(n).click();
    await expect(person.locator("main li").getByRole("button", { pressed: true })).toHaveCount(n);
  }
  await look(person, "fa-resources-search");
  await person.locator('main a[href*="/resources/compare"]').click();
  await expect(person.getByRole("columnheader")).toHaveCount(3);
  await look(person, "fa-compare");
  const lines = await person.getByRole("rowheader").count();
  await person.getByRole("link", { name: fa.compare.differences }).click();
  await person.waitForURL(/only=differences/);
  await expect.poll(() => person.getByRole("rowheader").count()).toBeLessThan(lines);
  await look(person, "fa-compare-differences");
});

test("a course is followed to its certificate, which goes nowhere by itself", async () => {
  await person.goto("/resources?source=quera");
  await person.locator('main li a[href^="/resources/"]').first().click();
  await look(person, "fa-course");
  await person.getByRole("button", { name: fa.resources.start }).click();
  await person.waitForURL(/\/saved\/[0-9a-f-]{36}/);
  await person.locator('[name="progress"]').selectOption("100");
  await submit(person, "progress");
  await person.locator('[name="certificate_url"]').fill("https://quera.org/certificate/example");
  await submit(person, "certificate_url");
  await expect(person.getByRole("link", { name: fa.saved.certificateOpen })).toBeVisible();
  await expect(person.locator('[name="progress"]')).toHaveValue("100");
  await person.reload();
  await expect(person.locator('[name="progress"]')).toHaveValue("100");
  await look(person, "fa-course-finished");
});

test("the page of a course fills the form of my own library", async () => {
  await person.goto("/saved?view=own");
  await person.locator("summary", { hasText: fa.saved.add }).click();
  await person.locator('[name="url"]').first().fill("https://www.coursera.org/learn/python");
  await person.getByRole("button", { name: fa.saved.linkButton }).click();
  await expect(person.getByText(fa.errors.codes["link-not-read"].closed).first()).toBeVisible();
  await person.locator('[name="url"]').first().fill("https://learn.microsoft.com/en-us/training/paths/get-started-with-artificial-intelligence-on-azure/");
  await person.getByRole("button", { name: fa.saved.linkButton }).click();
  await expect(person.locator('[name="title"]')).not.toHaveValue("", { timeout: 20_000 });
  await look(person, "fa-library-link");
});

test("exercises are found by topic and level", async () => {
  await person.goto("/practice");
  await person.getByLabel(fa.practice.anyTopic).selectOption("python");
  await person.waitForURL(/topic=python/);
  await expect(person.locator('main a[href^="https://quera.org/problemset/"]').first()).toBeVisible();
  await look(person, "fa-practice");
});

test("the course pages work in English, in light mode and on a phone", async ({ browser, baseURL }) => {
  const compare = await person.goto("/resources?q=sql").then(() => person.locator('main li a[href^="/resources/"]').evaluateAll((links) => links.slice(0, 3).map((a) => a.getAttribute("href")!.split("/").pop())));
  const pages = [
    ["resources-sites", "/resources?q=python"],
    ["compare", `/resources/compare?ids=${compare.join(",")}`],
    ["practice", "/practice"],
  ] as const;
  const storageState = await person.context().storageState();
  for (const [kind, prefix, options, cookie] of [
    ["en", "/en", { viewport: { width: 1440, height: 900 } }, undefined],
    ["fa-light", "", { viewport: { width: 1440, height: 900 } }, "light"],
    ["mobile", "", { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }, undefined],
  ] as const) {
    const context = await browser.newContext({ ...options, storageState, locale: prefix ? "en-US" : "fa-IR", timezoneId: "Asia/Tehran" });
    if (cookie) await context.addCookies([{ name: "resana_theme", value: cookie, url: baseURL! }]);
    const page = await context.newPage();
    for (const [name, path] of pages) {
      await page.goto(prefix + path);
      await look(page, `${kind}-${name}`);
    }
    await context.close();
  }
});

test("no course page has an accessibility fault, a script error or sideways scrolling", () => {
  expect(faults).toEqual([]);
});
