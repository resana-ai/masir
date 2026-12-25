import { type Browser, expect, type Locator, type Page } from "@playwright/test";
import { toLatinDigits } from "@resana/ui/format";
import fa from "../src/i18n/messages/fa.json" with { type: "json" };
import { violations } from "./axe";

export const CORE = process.env.CORE_URL ?? "http://localhost:8080";
const MAILPIT = process.env.MAILPIT_URL ?? "http://localhost:8025";

/** Core localizes the plain-text message to the language chosen at sign-up. */
export function verificationCode(text: unknown): string {
  if (typeof text !== "string") return "";
  return /(?<![\p{L}\p{N}_])\d{6}(?![\p{L}\p{N}_])/u.exec(toLatinDigits(text))?.[0] ?? "";
}

/** The six-digit code Core mailed to an address. */
async function mailedCode(address: string): Promise<string> {
  let code = "";
  await expect
    .poll(
      async () => {
        const found = await fetch(`${MAILPIT}/api/v1/search?query=${encodeURIComponent(`to:${address}`)}`).then((r) => r.json());
        const id = found.messages?.[0]?.ID;
        if (!id) return "";
        const mail = await fetch(`${MAILPIT}/api/v1/message/${id}`).then((r) => r.json());
        code = verificationCode(mail.Text);
        return code;
      },
      { timeout: 20_000 },
    )
    .toMatch(/^\d{6}$/);
  return code;
}

/** Somebody new: signs up on Core from this app's own sign-in link and comes back signed in. */
export async function newPerson(
  browser: Browser,
  name: string,
  path: string,
  email = `p${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}@resana.test`,
  password = `Synthetic-${Math.random().toString(36).slice(2)}-9!`,
): Promise<Page> {
  const context = await browser.newContext({ locale: "fa-IR", timezoneId: "Asia/Tehran", viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  page.on("pageerror", (error) => faults.push(`${name}: script error ${error.message}`));
  await page.goto(`/api/auth/login?returnTo=${encodeURIComponent(path)}`);
  await page.locator('a[href^="/signup"]').first().click();
  await page.locator("#name").fill(name);
  await page.locator("#email").fill(email);
  await page.locator("#password").fill(password);
  await page.locator('input[name="accept"]').check();
  await page.locator('form[action="/signup"] button[type="submit"]').click();
  const boxes = page.locator(".code-inputs input");
  await expect(boxes.first()).toBeVisible();
  await boxes.first().click();
  await page.keyboard.type(await mailedCode(email), { delay: 30 });
  await page.waitForURL(`**${path}`);
  return page;
}

/** What was wrong on the pages seen so far; the last test of a journey expects it to be empty. */
export const faults: string[] = [];

/** The parts that reach past the edge of the window, for the report of a page that scrolls sideways. */
const outside = (page: Page) =>
  page.evaluate(() => {
    const width = document.documentElement.clientWidth;
    return [...document.body.querySelectorAll("*")]
      .map((node) => ({ node, box: node.getBoundingClientRect() }))
      .filter(({ box }) => box.width > 0 && (box.left < -0.5 || box.right > width + 0.5))
      .slice(0, 6)
      .map(({ node, box }) => `${node.tagName.toLowerCase()}.${String(node.getAttribute("class")).slice(0, 60)} ${box.left.toFixed(1)}..${box.right.toFixed(1)}`)
      .join(" | ");
  });

/** The page as people get it: a heading, no sideways scrolling, no accessibility violation; a picture when SHOTS is set. */
export async function look(page: Page, name: string) {
  await expect(page.locator("h1").first()).toBeVisible();
  const began = Date.now();
  await page.waitForTimeout(250); // entry transitions change contrast while they run
  for (const violation of await violations(page)) faults.push(`${name}: ${violation}`);
  if (process.env.TIMES) {
    // what the page itself needed at its last full load, apart from what this check needed
    const [answered, loaded] = await page.evaluate(() => {
      const last = performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming;
      return [Math.round(last.responseEnd), Math.round(last.loadEventEnd)];
    });
    console.log(`time ${name}: answered ${answered} ms, loaded ${loaded} ms, check ${Date.now() - began} ms`);
  }
  const wide = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  if (wide > 0) faults.push(`${name}: scrolls sideways by ${wide}px (${await outside(page)})`);
  if (!process.env.SHOTS) return;
  // The signed-in pages scroll inside the window, so the window grows for the picture.
  const hidden = await page.evaluate(() => {
    const inner = document.querySelector(".workspace-scroll");
    inner?.scrollTo(0, 0);
    return inner && getComputedStyle(inner).overflowY === "auto" ? inner.scrollHeight - inner.clientHeight : 0;
  });
  const size = page.viewportSize()!;
  if (hidden) await page.setViewportSize({ ...size, height: size.height + hidden });
  await page.waitForTimeout(300);
  await page.screenshot({ path: `${process.env.SHOTS}/${name}.png`, fullPage: true });
  if (hidden) await page.setViewportSize(size);
}

/** A person who already has an account, for example a member of staff. */
export async function signIn(browser: Browser, email: string, password: string, path: string): Promise<Page> {
  const page = await (await browser.newContext({ locale: "fa-IR", timezoneId: "Asia/Tehran", viewport: { width: 1440, height: 900 } })).newPage();
  page.on("pageerror", (error) => faults.push(`${path}: script error ${error.message}`));
  await page.goto(`/api/auth/login?returnTo=${encodeURIComponent(path)}`);
  await page.locator("#email").fill(email);
  await page.locator('input[type="password"]').first().fill(password);
  await page.locator('form:has(input[type="password"]) button[type="submit"]').first().click();
  await page.waitForURL(`**${path}`);
  return page;
}

/** Presses the submit button of the form that holds a field. */
export const submit = (page: Page, field: string) => page.locator("form", { has: page.locator(`[name="${field}"]`) }).locator('button[type="submit"]').last().click();

/** Presses a button that asks first, and says yes. */
export async function agree(page: Page, button: Locator) {
  await button.click();
  await page.getByRole("alertdialog").getByRole("button").last().click();
}
export const button = (page: Page, name: string) => page.locator("main").getByRole("button", { name, exact: true });
/** Presses a button and gives the time until it shows that it is at work: the person sees that at once, however slow the server is. */
export async function press(button: Locator) {
  const reacted = await button.evaluate(async (node) => {
    const began = performance.now();
    (node as HTMLButtonElement).click();
    while (node.isConnected && node.getAttribute("aria-busy") !== "true") {
      if (performance.now() - began > 5_000) break;
      await new Promise(requestAnimationFrame);
    }
    return Math.round(performance.now() - began);
  });
  if (process.env.TIMES) console.log(`time until the button reacts: ${reacted} ms`);
  expect(reacted).toBeLessThan(1_000);
}
export const link = (page: Page, name: string) => page.locator("main").getByRole("link", { name, exact: true });
/** Chooses a level in a set of radio buttons that lie under their labels. */
export const choose = (group: Locator, level: number) => group.locator(`input[type="radio"][value="${level}"]`).check({ force: true });
/** The page once it is quiet, so a toast does not cover it. */
export async function picture(page: Page, name: string, path?: string) {
  if (path) await page.goto(path);
  else await page.reload();
  await look(page, name);
}

/** Somebody new who has a goal and a roadmap under way, planned without a model: where most of Masir begins. */
export async function plannedPerson(browser: Browser, name: string) {
  const person = await newPerson(browser, name, "/goals");
  await person.goto("/roles/backend-python-developer");
  await link(person, fa.role.setGoal).first().click();
  await expect(person.locator('[name="weekly_hours"]')).toBeVisible();
  const groups = person.locator('main fieldset:has(input[type="radio"][name^="level_"])');
  for (let i = 0; i < (await groups.count()); i++) await choose(groups.nth(i), [2, 1, 0][i % 3]!);
  await person.locator('[name="weekly_hours"]').fill("۱۲");
  await submit(person, "weekly_hours");
  await person.waitForURL(/\/goals\/[0-9a-f-]{36}$/);
  const goal = new URL(person.url()).pathname;
  await person.goto(`${goal}/roadmaps`);
  await person.getByLabel(fa.roadmaps.ai, { exact: true }).uncheck();
  await submit(person, "max_weeks");
  await expect(person.getByText(fa.roadmaps.ready)).toBeVisible({ timeout: 60_000 });
  await person.getByRole("link", { name: fa.roadmaps.review }).click();
  await person.waitForURL(/\/roadmaps\/[0-9a-f-]{36}$/);
  const roadmap = new URL(person.url()).pathname;
  await agree(person, button(person, fa.roadmap.start));
  await expect(person.getByText(fa.roadmap.draft)).toBeHidden();
  const milestone = (await person.locator(`main ol a[href^="${roadmap}/"]`).first().getAttribute("href"))!;
  return { person, goal, roadmap, milestone };
}
