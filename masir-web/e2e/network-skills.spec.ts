import { expect, type Page, test } from "@playwright/test";
import en from "../src/i18n/messages/en.json" with { type: "json" };
import { button, CORE, newPerson } from "./support";

const mode = process.env.MASIR_PROFILE_TEST;
test.skip(mode !== "1" && mode !== "denied", "Requires the private Core and Masir stacks and a private mail sink");

const profile = CORE + "/account/network";
const skill = "Python & Asyncio";
const unmatched = "Boutique binder setup";

async function localOnly(page: Page, baseURL: string | undefined) {
  await page.route("**/*", (route) => {
    const origin = new URL(route.request().url()).origin;
    return origin === baseURL || origin === CORE ? route.continue() : route.abort();
  });
}

async function expectPrivate(page: Page) {
  const form = page.locator("form#profile");
  await expect(form.locator('input[name="discoverable"]')).not.toBeChecked();
  await expect(form.locator('input[name="visible"]:checked')).toHaveCount(0);
}

test("a private profile suggests skills only after import and only a rated suggestion persists", async ({ browser, baseURL }) => {
  expect(CORE).toBe("http://localhost:8080");
  expect(baseURL).toBe("http://localhost:3350");
  expect(process.env.MAILPIT_URL).toBe("http://127.0.0.1:8030");
  const page = await newPerson(browser, "Cora Example", "/skills");
  try {
    await localOnly(page, baseURL);
    await page.goto(profile);
    await expectPrivate(page);
    const form = page.locator("form#profile");
    const names = form.locator('input[name="skills"]');
    await expect(names).toHaveValue("");
    await names.fill([skill, "پایتون و Asyncio", unmatched].join(", "));
    await form.locator('button[type="submit"]').click();
    await page.waitForURL(profile + "?done=saved");
    await expectPrivate(page);
    await expect(names).toHaveValue(/Boutique binder setup/);

    await page.goto("/en/skills");
    const known = page.locator("main details").filter({ hasText: skill });
    const empty = page.getByText(en.skills.empty, { exact: true });
    const importNow = button(page, en.skills.importNow);
    await expect(empty).toBeVisible();
    await expect(known).toHaveCount(0);
    await importNow.click();
    if (mode === "denied") {
      await expect(page.getByText(en.errors.codes["consent-required"], { exact: true }).first()).toBeVisible();
      await expect(page.getByText(unmatched, { exact: false })).toHaveCount(0);
      await expect(known).toHaveCount(0);
      await page.reload();
      await expect(empty).toBeVisible();
      await page.goto(profile);
      await expectPrivate(page);
      await expect(names).toHaveValue(/Boutique binder setup/);
      return;
    }
    await expect(page.getByText(unmatched, { exact: false })).toBeVisible();
    await expect(known).toHaveCount(1);
    await expect(empty).toBeVisible();
    await page.reload();
    await expect(empty).toBeVisible();
    await expect(known).toHaveCount(0);

    await importNow.press("Enter");
    await known.locator("summary").press("Enter");
    await expect(known.locator('input[name="level"]:checked')).toHaveCount(0);
    await known.locator('input[name="level"][value="2"]').check();
    await known.locator('button[type="submit"]').click();
    await expect(empty).toHaveCount(0);
    await page.reload();
    await expect(known).toHaveCount(1);
    await expect(known.locator('input[name="level"]:checked')).toHaveValue("2");
    await expect(page.getByText(unmatched, { exact: false })).toHaveCount(0);
    await page.goto(profile);
    await expectPrivate(page);
    await expect(names).toHaveValue(/Boutique binder setup/);
  } finally {
    await page.context().close();
  }
});

test("skill and role searches survive reload without creating a rating", async ({ browser, baseURL }) => {
  expect(CORE).toBe("http://localhost:8080");
  expect(baseURL).toBe("http://localhost:3350");
  expect(process.env.MAILPIT_URL).toBe("http://127.0.0.1:8030");
  const page = await newPerson(browser, "Eli Example", "/en/skills");
  try {
    await localOnly(page, baseURL);
    const search = page.locator('main [role="search"] input[type="search"]');
    await search.fill("Asyncio");
    await page.waitForURL("**/en/skills?q=Asyncio");
    await page.reload();
    await expect(search).toHaveValue("Asyncio");
    const known = page.locator("main details").filter({ hasText: skill });
    await known.locator("summary").click();
    await expect(known.locator('input[name="level"]')).toHaveCount(5);
    await expect(known.locator('input[name="level"]:checked')).toHaveCount(0);
    await expect(page.getByText(en.skills.empty, { exact: true })).toBeVisible();
    await page.goto("/en/roles");
    await search.fill("Python");
    await page.waitForURL("**/en/roles?q=Python");
    await page.reload();
    await expect(search).toHaveValue("Python");
    await page.locator('main a[href="/en/roles/backend-python-developer"]').press("Enter");
    await page.waitForURL("**/en/roles/backend-python-developer");
    await expect(page.getByRole("heading", { level: 1, name: /Python/ })).toBeVisible();
    await page.goto("/en/skills");
    await expect(page.getByText(en.skills.empty, { exact: true })).toBeVisible();
  } finally {
    await page.context().close();
  }
});
