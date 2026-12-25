import { expect, type Page, test } from "@playwright/test";
import fa from "../src/i18n/messages/fa.json" with { type: "json" };
import { agree, button, CORE, faults, look, newPerson, picture, plannedPerson, submit } from "./support";

/** What a person shares with others: a cohort, a study group, other products, and taking everything back. */
const ORG = "آموزشگاه آیندهٔ روشن";
const COHORT = "کارآموزان پاییز";

let person: Page;
let admin: Page;
let goal = "";
let program = "";
let code = "";

// Every part stands alone: after a failed one, somebody new with a goal and a roadmap goes on.
test.beforeAll(async ({ browser }) => {
  test.setTimeout(240_000);
  ({ person, goal } = await plannedPerson(browser, "سارا محمدی"));
});
test.afterEach(() => expect(faults.splice(0)).toEqual([])); // accessibility, script errors, sideways scrolling
test.afterAll(async () => {
  await person?.context().close();
  await admin?.context().close();
});

test.describe.serial("a cohort of an organisation", () => {
  test("an organisation makes a cohort", async ({ browser }) => {
    admin = await newPerson(browser, "امیر رضایی", "/programs");
    await expect(admin.getByText(fa.programs.adminsOnly)).toBeVisible();
    await admin.goto(`${CORE}/orgs/new`);
    await admin.locator("#name").fill(ORG);
    await admin.locator('form[action="/orgs/new"] button[type="submit"]').click();
    await admin.waitForURL(/\/orgs\/(?!new)[^/]+/);
    const org = /\/orgs\/([^/?]+)/.exec(admin.url())![1];
    await admin.goto(`${CORE}/orgs/${org}/products`);
    const add = admin.locator(`form[action="/orgs/${org}/products/masir"]`, { has: admin.locator('input[value="install"]') }).first();
    await add.evaluate((form) => form.closest("details")?.setAttribute("open", ""));
    await add.locator('button[type="submit"]').click();
    await expect(admin.locator(`form[action="/orgs/${org}/products/masir"] input[value="uninstall"]`).first()).toBeAttached();
    await admin.goto(`/api/auth/login?returnTo=${encodeURIComponent("/programs")}`);
    await admin.waitForURL("**/programs");
    await expect(admin.getByText(fa.programs.empty)).toBeVisible();
    await look(admin, "fa-programs-empty");
    await admin.locator('[name="name"]').fill(COHORT);
    await admin.locator('[name="capacity"]').fill("۳۰");
    await submit(admin, "capacity");
    await expect(admin.locator("main code").first()).toBeVisible();
    code = (await admin.locator("main code").first().innerText()).trim();
    expect(code).toMatch(/^[A-Z0-9]{4}(-[A-Z0-9]{4}){2}$/);
    await picture(admin, "fa-programs");
    await expect(admin.locator("main code")).toHaveCount(0);
    program = (await admin.locator('main a[href^="/programs/"]').first().getAttribute("href"))!;
  });

  test("the person joins with the code and decides what is shown", async () => {
    await person.goto("/cohorts");
    await look(person, "fa-cohorts-empty");
    await person.locator('[name="code"]').fill("AAAA-BBBB-CCCC");
    await submit(person, "code");
    await expect(person.getByText(fa.errors.codes["join-code-invalid"]).first()).toBeVisible();
    await person.goto(`/join/${code}`);
    await expect(person.locator('[name="code"]')).toHaveValue(code);
    await submit(person, "code");
    await expect(person.getByText(COHORT)).toBeVisible();
    await expect(person.getByText(fa.cohorts.notSharing)).toBeVisible();
    await admin.goto(program);
    await expect(admin.getByText(fa.programs.tooFew)).toBeVisible();
    await expect(admin.getByText(fa.programs.sharingNone)).toBeVisible();
    await agree(person, button(person, fa.cohorts.share));
    await expect(button(person, fa.cohorts.stop)).toBeVisible();
    await picture(person, "fa-cohorts", "/cohorts");
    await admin.reload();
    await expect(admin.locator("main table tbody tr")).toHaveCount(1);
    await look(admin, "fa-program");
    await agree(person, button(person, fa.cohorts.leave));
    await expect(person.getByText(fa.cohorts.empty)).toBeVisible();
    await agree(admin, button(admin, fa.programs.close));
    await expect(button(admin, fa.programs.close)).toBeHidden();
    await person.locator('[name="code"]').fill(code);
    await submit(person, "code");
    await expect(person.getByText(fa.errors.codes["join-code-invalid"]).first()).toBeVisible();
  });
});

test("a study group shares a plan and a topic goes into my own week", async ({ browser }) => {
  await person.goto("/study-groups");
  await person.locator('[name="name"]').fill("هم‌خوانی پایتون");
  await submit(person, "name");
  await expect(person.getByText(fa.study.codeOnce)).toBeVisible();
  const shared = (await person.locator("main code").innerText()).trim();
  admin ??= await newPerson(browser, "امیر رضایی", "/study-groups");
  await admin.goto("/study-groups");
  await admin.locator('[name="code"]').fill(shared);
  await submit(admin, "code");
  await expect(admin.getByText("هم‌خوانی پایتون")).toBeVisible();
  await admin.locator("main summary").first().click();
  await admin.locator('[name="title"]').fill("خواندن فصل اول و حل تمرین‌ها");
  const due = new Date(Date.now() + 9 * 86_400_000).toISOString().slice(0, 10);
  await admin.locator('[name="due_on"]').evaluate((field, value) => {
    (field as HTMLInputElement).value = value;
  }, due);
  await submit(admin, "title");
  await expect(admin.getByText(fa.study.topicAdded).first()).toBeVisible();
  await person.reload();
  await button(person, fa.study.toMyWeek).click();
  await expect(person.getByText(fa.study.inMyWeek).first()).toBeVisible();
  await picture(person, "fa-study-groups");
});

test("the goal shows what other products really have, and what they reported", async () => {
  const sohbat: { public_url?: string } = await fetch(`${CORE}/platform/v1/products/sohbat`).then((r) => (r.ok ? r.json() : {}));
  await person.goto(goal);
  await expect(person.getByText(fa.together.loading)).toBeHidden();
  for (const link of await person.locator("main a[href^='http']").all()) {
    const href = (await link.getAttribute("href"))!;
    expect(href).not.toMatch(/سارا|usr_/);
  }
  if (sohbat.public_url) {
    await expect(person.getByRole("link", { name: fa.together.practise })).toHaveAttribute("href", /\/practice$/);
  }
  const file = await person.request.get("/api/calendar");
  expect(file.status()).toBe(200);
  expect(await file.text()).toContain("BEGIN:VCALENDAR");
});

test("connections, the export and the deletion are the person's own", async () => {
  await picture(person, "fa-account", "/account");
  const connect = person.locator("main li").getByRole("button").first();
  const label = await connect.getAttribute("aria-label");
  await connect.click();
  const ask = person.getByRole("alertdialog");
  if (await ask.isVisible().catch(() => false)) await ask.getByRole("button").last().click();
  await expect(connect).not.toHaveAttribute("aria-label", label!);
  const wait = person.waitForEvent("download");
  await person.locator('a[href="/api/export"]').click();
  const chunks: Buffer[] = [];
  for await (const chunk of await (await wait).createReadStream()) chunks.push(chunk as Buffer);
  expect(Object.keys(JSON.parse(Buffer.concat(chunks).toString("utf8"))).length).toBeGreaterThan(3);
  await agree(person, button(person, fa.account.delete));
  await expect(person.getByText(fa.account.deleteDone).first()).toBeVisible();
  await person.goto("/goals");
  await expect(person.getByText(fa.goals.empty)).toBeVisible();
});
