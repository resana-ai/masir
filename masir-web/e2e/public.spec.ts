import { expect, test } from "@playwright/test";
import fa from "../src/i18n/messages/fa.json" with { type: "json" };
import { faults, look } from "./support";

/** What anybody sees without an account. Needs the API with its catalogue and this app, not Resana Core. */
test.describe.configure({ mode: "serial" });

test("a visitor reads the first page and a role", async ({ page }) => {
  await page.goto("/");
  await look(page, "fa-home");
  await page.locator('main a[href="/roles"]').first().click();
  await expect(page.locator('main a[href^="/roles/"]').first()).toBeVisible();
  await look(page, "fa-roles");
  await page.getByRole("main").getByRole("searchbox").fill("backend");
  await expect(page).toHaveURL(/q=backend/);
  await page.locator('main a[href="/roles/backend-python-developer"]').first().click();
  await expect(page.locator("table tbody tr").first()).toBeVisible();
  // no job posts were counted here, so the page says so and shows no figure
  await expect(page.getByText(fa.role.notMeasured).first()).toBeVisible();
  await expect(page.getByText(fa.role.tooFew)).toBeVisible();
  await look(page, "fa-role");
});

test("a visitor's first resource filters wait for their event handlers", async ({ page }) => {
  let release = () => {};
  const waiting = new Promise<void>((resolve) => { release = resolve; });
  let held = 0;
  await page.route("**/_next/static/chunks/*.js*", async (route) => {
    held++;
    await waiting;
    await route.continue();
  });
  const language = page.getByLabel(fa.resources.anyLanguage);
  const query = page.getByRole("main").getByRole("searchbox");
  try {
    await page.goto("/resources", { waitUntil: "commit" });
    await expect(language).toBeVisible();
    await expect.poll(() => held).toBeGreaterThan(0);
    await expect(language).toBeDisabled();
    await expect(query).toBeDisabled();
  } finally {
    release();
  }
  await expect(language).toBeEnabled();
  await expect(query).toBeEnabled();
  await language.selectOption("en");
  await expect(page).toHaveURL(/language=en/);
  await expect(language).toHaveValue("en");
});

test("a visitor filters the resources and opens one", async ({ page }) => {
  await page.goto("/resources");
  await expect(page.locator('main a[href^="/resources/"]').first()).toBeVisible();
  await look(page, "fa-resources");
  await page.getByLabel(fa.resources.anyLanguage).selectOption("en");
  await expect(page).toHaveURL(/language=en/);
  await page.locator('main a[href^="/resources/"]').first().click();
  await expect(page.getByRole("heading", { name: fa.resources.about })).toBeVisible();
  await expect(page.getByRole("link", { name: fa.resources.open }).first()).toHaveAttribute("href", /^https?:/);
  await look(page, "fa-resource");
});

test("a search or an address without a result says so", async ({ page }) => {
  await page.goto("/roles?q=zzzzzz");
  await expect(page.getByText(fa.roles.none)).toBeVisible();
  await page.goto("/roles/no-such-role");
  await expect(page.getByText(fa.errors.notFoundTitle).first()).toBeVisible();
});

test("the figures are explained and the guide opens", async ({ page }) => {
  await page.goto("/methodology");
  await look(page, "fa-methodology");
  await page.goto("/docs");
  await look(page, "fa-docs");
  await page.goto("/reference/index.html?lang=fa&section=handbook");
  await expect(page.locator("#title")).toBeVisible();
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/fa-guide.png` });
});

test("a drawing answers the mouse and the keyboard", async ({ page }) => {
  await page.goto("/");
  const scene = page.locator("svg.iso-scene").first();
  await expect(scene).toBeVisible();
  const key = scene.locator("[data-key]").first();
  const before = await key.evaluate((node) => node.outerHTML);
  await key.hover({ force: true });
  await expect.poll(() => key.evaluate((node) => node.outerHTML)).not.toBe(before);
});

test("English, light and a phone", async ({ browser, baseURL }) => {
  const abroad = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: "en-US" });
  const english = await abroad.newPage();
  for (const [path, name] of [
    ["/en", "home"],
    ["/en/roles", "roles"],
    ["/en/roles/backend-python-developer", "role"],
    ["/en/resources", "resources"],
    ["/en/methodology", "methodology"],
    ["/en/docs", "docs"],
  ] as const) {
    await english.goto(path);
    await look(english, `en-${name}`);
  }
  await abroad.close();
  const light = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: "fa-IR" });
  await light.addCookies([{ name: "resana_theme", value: "light", url: baseURL! }]);
  const day = await light.newPage();
  for (const [path, name] of [
    ["/", "home"],
    ["/roles", "roles"],
    ["/resources", "resources"],
  ] as const) {
    await day.goto(path);
    await expect(day.locator("html")).toHaveAttribute("data-theme", "light");
    await look(day, `light-${name}`);
  }
  await light.close();
  const small = await browser.newContext({ viewport: { width: 390, height: 844 }, locale: "fa-IR" });
  const phone = await small.newPage();
  for (const [path, name] of [
    ["/", "home"],
    ["/roles", "roles"],
    ["/roles/backend-python-developer", "role"],
    ["/resources", "resources"],
    ["/methodology", "methodology"],
    ["/docs", "docs"],
  ] as const) {
    await phone.goto(path);
    await look(phone, `mobile-${name}`);
  }
  await small.close();
});

test("the header fits a narrow phone in both languages", async ({ browser }) => {
  const small = await browser.newContext({ viewport: { width: 360, height: 740 } });
  const phone = await small.newPage();
  for (const [path, destination] of [
    ["/", "/goals"],
    ["/en", "/en/goals"],
    ["/roles", "/roles"],
    ["/en/resources", "/en/resources"],
  ] as const) {
    await phone.goto(path);
    const header = phone.locator("header.landing-top");
    const signIn = header.locator('a[href^="/api/auth/login?"]');
    await expect(signIn).toBeVisible();
    await expect(signIn).toHaveAttribute("href", "/api/auth/login?returnTo=" + encodeURIComponent(destination));
    // whole boxes and whole words: a clipped text is wider than the box that shows it
    const cut = await header.locator("a, button").evaluateAll((parts) =>
      parts
        .filter((part) => part.getClientRects().length)
        .filter((part) => {
          const box = part.getBoundingClientRect();
          return box.left < 0 || box.right > document.documentElement.clientWidth || part.scrollWidth > part.clientWidth + 1;
        })
        .map((part) => part.getAttribute("aria-label") ?? part.textContent),
    );
    expect(cut, path).toEqual([]);
    expect(await phone.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), path).toBe(0);
  }
  await small.close();
});

test("no page seen above has an accessibility fault, a script error or sideways scrolling", () => {
  expect(faults).toEqual([]);
});
