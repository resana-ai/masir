import { expect, test } from "@playwright/test";

test.use({ hasTouch: true, reducedMotion: "reduce" });

for (const lang of ["fa", "en"] as const) {
  test(`guide controls fit and restore focus after selection in ${lang}`, async ({ page, baseURL }) => {
    if (!baseURL) throw new Error("A test server URL is required");
    const origin = new URL(baseURL).origin;
    await page.route("**/*", (route) => {
      const request = route.request();
      return new URL(request.url()).origin === origin && request.method() === "GET"
        ? route.continue()
        : route.abort();
    });
    await page.setViewportSize({ width: 375, height: 860 });
    await page.goto(lang === "fa" ? "/docs" : "/en/docs");
    const directory = page.locator(".guide-browser aside nav");
    const entries = directory.locator("summary, a");
    await expect(entries.first()).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    expect(await entries.count()).toBeGreaterThan(3);
    for (const width of [375, 320, 1440]) {
      await page.setViewportSize({ width, height: 860 });
      const broken = await entries.evaluateAll((items) =>
        items.flatMap((el) => {
          const r = el.getBoundingClientRect();
          const clipped = r.left < -1 || r.right > innerWidth + 1 || el.scrollWidth > el.clientWidth + 1;
          return clipped || r.width < 43.9 || r.height < 43.9
            ? [{ name: el.textContent?.trim(), w: r.width, h: r.height }]
            : [];
        }),
      );
      expect(broken, `guide links at ${width}px`).toEqual([]);
    }
    await page.setViewportSize({ width: 375, height: 860 });
    const result = directory.locator('a[href="#guide-steps"]').nth(1);
    await result.tap();
    await expect(result).toHaveAttribute("aria-current", "step");
    await expect(page.locator("#instructions")).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(result).toBeFocused();
  });
}
