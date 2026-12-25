import { expect, test } from "@playwright/test";
import en from "../src/i18n/messages/en.json" with { type: "json" };
import fa from "../src/i18n/messages/fa.json" with { type: "json" };

// Run only with the 21 exercise entries in talent-masir-practice30.py.
test.skip(process.env.MASIR_PRACTICE_TEST !== "1", "Requires the isolated practice catalogue");
test.use({ hasTouch: true });

for (const language of ["en", "fa"] as const) {
  test(`exercise search keeps the exact topic, level and position in ${language}`, async ({ page, baseURL }) => {
    expect(baseURL).toBe("http://localhost:3350");
    const texts = language === "en" ? en : fa;
    const touch = language === "fa";
    await page.setViewportSize({ width: touch ? 375 : 1440, height: 950 });
    const path = language === "en" ? "/en/practice" : "/practice";
    let outside = false;
    await page.route("**/*", (route) => {
      if (new URL(route.request().url()).origin === baseURL) return route.continue();
      outside = true;
      return route.abort();
    });
    await page.goto(path);
    const main = page.locator("main");
    const search = main.getByRole("searchbox", { name: texts.practice.search });
    const topic = main.getByLabel(texts.practice.anyTopic, { exact: true });
    const level = main.getByLabel(texts.practice.anyLevel, { exact: true });
    const links = main.locator('li a[href^="https://lessons.example/problems/"]');
    const expected = (start: number, count: number) => Array.from({ length: count }, (_, index) => start + index);
    const rows = async (numbers: number[]) => {
      await expect(links).toHaveCount(numbers.length);
      const addresses = await links.evaluateAll((items) => items.map((node) => node.getAttribute("href")));
      expect(addresses).toEqual(numbers.map((n) => "https://lessons.example/problems/" + n));
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
    };
    await rows(expected(1, 15));
    await search.fill("Orbit");
    await page.waitForURL((url) => url.searchParams.get("q") === "Orbit");
    await topic.selectOption("python");
    await page.waitForURL((url) => url.searchParams.get("topic") === "python");
    await level.selectOption("easy");
    await page.waitForURL((url) => url.searchParams.get("level") === "easy");
    await rows(expected(1, 15));
    const next = main.getByRole("link", { name: texts.common.nextPage, exact: true });
    if (touch) await next.tap();
    else await next.press("Enter");
    await page.waitForURL((url) => url.searchParams.get("page") === "2");
    await rows(expected(16, 3));
    await page.reload();
    expect(Object.fromEntries(new URL(page.url()).searchParams)).toEqual({ q: "Orbit", topic: "python", level: "easy", page: "2" });
    await expect(search).toHaveValue("Orbit");
    await expect(topic).toHaveValue("python");
    await expect(level).toHaveValue("easy");
    await rows(expected(16, 3));
    await level.selectOption("hard");
    await page.waitForURL((url) => url.searchParams.get("level") === "hard" && !url.searchParams.has("page"));
    await rows([19]);
    await search.fill("NoStoredMatch");
    await expect(main.getByText(texts.practice.none, { exact: true })).toBeVisible();
    await main.getByRole("button", { name: texts.common.clearFilters }).click();
    await page.waitForURL(baseURL + path);
    await rows(expected(1, 15));
    await expect(search).toHaveValue("");
    expect(outside).toBe(false);
  });
}
