import { expect, test } from "@playwright/test";
import { newPerson } from "./support";

/** 20 people at once for 30 seconds on the busiest addresses. Only with LOAD=1; the numbers compare builds, not capacity. */
const API = process.env.API_INTERNAL_URL ?? "http://localhost:9350";
const PEOPLE = 20;
const SECONDS = 30;

test("the busiest addresses under many people", async ({ browser, baseURL }) => {
  test.skip(process.env.LOAD !== "1", "set LOAD=1");
  test.setTimeout(240_000);
  const page = await newPerson(browser, "مینا رستمی", "/goals");
  const cookies = await page.context().cookies(baseURL);
  const cookie = cookies.map(({ name, value }) => `${name}=${value}`).join("; ");
  await page.context().close();
  const addresses: [string, string, Record<string, string>][] = [
    ["my goals", `${baseURL}/goals`, { cookie }],
    ["roles", `${baseURL}/roles`, {}],
    ["courses from the API", `${API}/api/v1/resources`, {}],
  ];
  for (const [name, url, headers] of addresses) {
    const times: number[] = [];
    const bad: string[] = [];
    const until = Date.now() + SECONDS * 1000;
    await Promise.all(
      Array.from({ length: PEOPLE }, async () => {
        while (Date.now() < until) {
          const began = performance.now();
          try {
            const answer = await fetch(url, { headers, redirect: "manual" });
            await answer.arrayBuffer();
            if (answer.status !== 200) bad.push(String(answer.status));
          } catch (error) {
            bad.push(error instanceof Error ? error.name : "error");
          }
          times.push(performance.now() - began);
        }
      }),
    );
    times.sort((a, b) => a - b);
    const at = (share: number) => Math.round(times[Math.floor((times.length - 1) * share)] ?? 0);
    console.log(`LOAD ${name}: ${times.length} requests, median ${at(0.5)} ms, p95 ${at(0.95)} ms, errors ${bad.length} ${[...new Set(bad)].join(" ")}`);
    expect(bad, name).toEqual([]);
  }
});
