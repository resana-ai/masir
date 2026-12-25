import { expect, type Page, test } from "@playwright/test";
import fa from "../src/i18n/messages/fa.json" with { type: "json" };
import { button, faults, look, plannedPerson, submit } from "./support";

/** The signed-in pages in English, in light mode and on a phone, with something on each of them. */
let person: Page;
let pages: (readonly [string, string])[] = [];

test.beforeAll(async ({ browser }) => {
  test.setTimeout(300_000);
  const { person: made, goal, roadmap, milestone } = await plannedPerson(browser, "سارا محمدی");
  person = made;
  await person.goto("/resources?language=fa");
  await person.goto((await person.locator('main a[href^="/resources/"]').first().getAttribute("href"))!);
  await button(person, fa.resources.save).click();
  await expect(button(person, fa.resources.unsave)).toBeVisible();
  await person.goto("/saved?view=own");
  await person.locator("summary", { hasText: fa.saved.add }).click();
  await person.locator('[name="title"]').fill("پایتون روان");
  await person.locator('[name="author"]').fill("لوسیانو رامالیو");
  await submit(person, "author");
  await expect(person.getByRole("link", { name: "پایتون روان" })).toBeVisible();
  await person.goto("/compare");
  const mine = await person.locator('[name="a"]').inputValue();
  const others = await person.locator('[name="b"] option').evaluateAll((all) => all.map((one) => (one as HTMLOptionElement).value));
  const other = others.find((value) => value && value !== mine)!;
  pages = [
    ["goals", "/goals"],
    ["goal", goal],
    ["gaps", `${goal}/gaps`],
    ["roadmaps", `${goal}/roadmaps`],
    ["roadmap", roadmap],
    ["milestone", milestone],
    ["week", "/week"],
    ["week-changes", "/week/changes"],
    ["skills", "/skills"],
    ["saved", "/saved"],
    ["library", "/saved?view=own"],
    ["cohorts", "/cohorts"],
    ["study-groups", "/study-groups"],
    ["paths", `/compare?a=${mine}&b=${other}`],
    ["month", "/month"],
    ["review", "/review"],
    ["reminders", "/reminders"],
    ["account", "/account"],
  ];
});
test.afterEach(() => expect(faults.splice(0)).toEqual([])); // accessibility, script errors, sideways scrolling
test.afterAll(async () => {
  await person?.context().close();
});

const WIDE = { width: 1440, height: 900 };
const PHONE = { width: 390, height: 844 };
for (const [mode, start, viewport] of [
  ["en", "/en", WIDE],
  ["light", "", WIDE],
  ["mobile", "", PHONE],
  ["en-mobile", "/en", PHONE],
] as const) {
  test(`every signed-in page works: ${mode}`, async ({ browser, baseURL }) => {
    test.setTimeout(240_000);
    const storageState = await person.context().storageState();
    const context = await browser.newContext({ storageState, viewport, locale: start ? "en-US" : "fa-IR", timezoneId: "Asia/Tehran" });
    if (mode === "light") await context.addCookies([{ name: "resana_theme", value: "light", url: baseURL! }]);
    const page = await context.newPage();
    page.on("pageerror", (error) => faults.push(`${mode}: script error ${error.message}`));
    for (const [name, path] of pages) {
      await page.goto(`${start}${path}`);
      await look(page, `${mode}-${name}`);
    }
    await context.close();
  });
}
