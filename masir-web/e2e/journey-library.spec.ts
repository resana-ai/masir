import { expect, type Page, test } from "@playwright/test";
import fa from "../src/i18n/messages/fa.json" with { type: "json" };
import { agree, button, faults, link, look, picture, plannedPerson, submit } from "./support";

/** Learning resources, notes, the month, the calendar and reminders of a person whose roadmap is under way. */
let person: Page;

// Every part stands alone: after a failed one, somebody new with a goal and a roadmap goes on.
test.beforeAll(async ({ browser }) => {
  test.setTimeout(240_000);
  ({ person } = await plannedPerson(browser, "سارا محمدی"));
});
test.afterEach(() => expect(faults.splice(0)).toEqual([])); // accessibility, script errors, sideways scrolling
test.afterAll(async () => {
  await person?.context().close();
});

test("the Persian catalogue says when an address was checked and when a price is unknown", async () => {
  await person.goto("/resources?language=fa");
  await expect(person.locator('main a[href^="/resources/"]').first()).toBeVisible();
  await look(person, "fa-resources-persian");
  await person.locator('main a[href^="/resources/"]').first().click();
  await expect(person.getByText(fa.resources.checkedLabel)).toBeVisible();
});

test.describe.serial("a library of my own", () => {
  test("a book of my own goes into the library and the week", async () => {
    await person.goto("/saved?view=own");
    await expect(person.getByText(fa.saved.ownEmpty)).toBeVisible();
    await person.locator("summary", { hasText: fa.saved.add }).click();
    await person.locator('[name="title"]').fill("پایتون روان");
    await person.locator('[name="author"]').fill("لوسیانو رامالیو");
    await submit(person, "author");
    await person.getByRole("link", { name: "پایتون روان" }).click();
    await person.locator('[name="progress"]').selectOption("40");
    await person.locator('[name="notes"]').fill("مولد مقدارها را یکی‌یکی می‌سازد و همه را در حافظه نگه نمی‌دارد.\nتزئینگر تابعی است که تابع دیگری را می‌گیرد و تابع تازه‌ای برمی‌گرداند.");
    await submit(person, "notes");
    await expect(person.getByText(fa.common.saved).first()).toBeVisible();
    await picture(person, "fa-library-item");
    await picture(person, "fa-library", "/saved?view=own");
    await person.goto("/week");
    await person.locator("summary", { hasText: fa.week.addTask }).click();
    await person.locator('[name="library_item_id"]').selectOption({ label: "پایتون روان" });
    await submit(person, "library_item_id");
    await expect(person.getByRole("link", { name: "پایتون روان" })).toBeVisible();
    await expect(person.getByText(fa.week.ownTask, { exact: true })).toBeVisible();
    await picture(person, "fa-week-own");
  });

  test("notes become review cards that come back", async () => {
    await person.goto("/saved?view=own");
    await person.locator("main ul li a").first().click();
    await person.locator('[name="notes"]').fill("تابع generator با yield هر بار یک مقدار می‌دهد و حافظهٔ کمی می‌گیرد.\nلیست تغییرپذیر است ولی تاپل نه.");
    await submit(person, "notes");
    await expect(person.getByText(fa.common.saved).first()).toBeVisible();
    const add = person.locator("form", { has: person.locator('[name="question"]') }).last();
    await add.locator('[name="question"]').fill("فرق لیست و تاپل چیست؟");
    await add.locator('[name="answer"]').fill("لیست تغییرپذیر است و تاپل نه.");
    await add.locator('button[type="submit"]').click();
    await expect(person.getByText(fa.cards.added).first()).toBeVisible();
    await picture(person, "fa-library-cards");
    await person.goto("/review");
    await expect(person.getByText("فرق لیست و تاپل چیست؟")).toBeVisible();
    await button(person, fa.cards.show).click();
    await look(person, "fa-review");
    await button(person, fa.cards.knew).click();
    await expect(person.getByText(fa.cards.allDone)).toBeVisible();
  });
});

test("the month is counted, shown to somebody by link, and taken back", async ({ browser }) => {
  // A new plan and a partly read book do not count as completed activity.
  // Finish an actual task so this journey also works when run by itself.
  await person.goto("/week");
  const finish = button(person, fa.week.finish).or(person.locator("main").getByRole("button", { name: /^انجام شد:/ }));
  await expect(finish.first()).toBeVisible();
  const open = await finish.count();
  await finish.first().click();
  await expect(finish).toHaveCount(open - 1);
  await person.goto("/month");
  await look(person, "fa-month");
  const note = "این ماه یکی از کارهای برنامه‌ام را تمام کردم.";
  await person.locator('[name="note"]').fill(note);
  await submit(person, "note");
  const address = (await person.locator("main code").innerText()).trim();
  const other = await (await browser.newContext({ locale: "fa-IR" })).newPage();
  await other.goto(address);
  await expect(other.getByText(note)).toBeVisible();
  await look(other, "fa-shared-month");
  await agree(person, button(person, fa.month.stop));
  await expect(person.getByText(fa.month.stopped).first()).toBeVisible();
  await other.reload();
  await expect(other.getByText(fa.errors.notFoundTitle).first()).toBeVisible();
  await other.context().close();
});

test("the plan follows my calendar only after I accept", async () => {
  await person.goto("/week");
  await person.locator("main").getByRole("link", { name: fa.week.adapt }).click();
  await person.waitForURL(/\/week\/changes/);
  await look(person, "fa-week-changes");
  const at = (days: number) => new Date(Date.now() + days * 86_400_000).toISOString().slice(0, 10).replaceAll("-", "");
  const events = `BEGIN:VEVENT\r\nUID:sara@example.com\r\nSUMMARY:سفر خانوادگی\r\nDTSTART;VALUE=DATE:${at(0)}\r\nDTEND;VALUE=DATE:${at(40)}\r\nEND:VEVENT\r\n`;
  await person.locator('input[type="file"]').setInputFiles({
    name: "calendar.ics",
    mimeType: "text/calendar",
    buffer: Buffer.from(`BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//EN\r\n${events}END:VCALENDAR\r\n`),
  });
  await submit(person, "start");
  await expect(person.getByText(fa.adapt.result)).toBeVisible();
  await expect(person.getByText("سفر خانوادگی")).toHaveCount(0);
  await look(person, "fa-week-calendar");
  await button(person, fa.adapt.accept).or(person.locator("main").getByRole("button", { name: /^قبول:/ })).last().click();
  await expect(person.getByText(fa.adapt.settled)).toBeVisible();
  await picture(person, "fa-week-answers");
  await person.getByRole("button", { name: fa.adapt.undo }).first().click();
  await expect(person.getByText(fa.adapt.declined, { exact: true }).first()).toBeVisible();
});

test("reminders follow the person", async () => {
  await person.goto("/reminders");
  await look(person, "fa-reminders");
  await person.locator('[name="weekly_plan_time"]').selectOption("09:30");
  await submit(person, "channel");
  await expect(person.getByText(fa.common.saved).first()).toBeVisible();
  await person.reload();
  await expect(person.locator('[name="weekly_plan_time"]')).toHaveValue("09:30");
  await button(person, fa.reminders.pause).click();
  await expect(person.getByText(fa.reminders.paused).first()).toBeVisible();
  await button(person, fa.reminders.resume).click();
  await expect(button(person, fa.reminders.pause)).toBeVisible();
  await agree(person, button(person, fa.reminders.feedNew));
  const field = person.getByRole("textbox", { name: fa.reminders.feedAddress });
  await expect(field).toHaveAttribute("readonly", "");
  const address = await field.inputValue();
  const feed = await person.request.get(address);
  expect(feed.status()).toBe(200);
  expect(await feed.text()).toContain("BEGIN:VCALENDAR");
  await person.reload();
  await expect(field).toHaveCount(0);
  await button(person, fa.reminders.feedNew).press("Enter");
  const renewal = person.getByRole("alertdialog");
  await expect(renewal).toContainText(fa.reminders.feedBody);
  await person.keyboard.press("Escape");
  await expect(renewal).toBeHidden();
  expect((await person.request.get(address)).status()).toBe(200);
  await agree(person, button(person, fa.reminders.feedRemove));
  await expect(person.getByText(fa.reminders.feedOff).first()).toBeVisible();
  expect((await person.request.get(address)).status()).toBeGreaterThanOrEqual(400);
});

test("two roles are compared with my own skills", async () => {
  await person.goto("/goals");
  await link(person, fa.goals.compare).click();
  await expect(person.getByText(fa.paths.few)).toBeVisible();
  const mine = await person.locator('[name="a"]').inputValue();
  const others = await person.locator('[name="b"] option').evaluateAll((all) => all.map((one) => (one as HTMLOptionElement).value));
  await person.locator('[name="b"]').selectOption(others.find((value) => value && value !== mine)!);
  await button(person, fa.paths.compare).click();
  await expect(person.locator("main thead th")).toHaveCount(2);
  await expect(link(person, fa.paths.openGoal).first()).toBeVisible();
  await look(person, "fa-paths");
});
