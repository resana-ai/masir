import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { begun, monthKey, monthName, moved, readMonth } from "./month";

beforeEach(() => vi.useFakeTimers({ now: new Date("2026-12-23T08:00:00Z") }));
afterEach(() => vi.useRealTimers());

it("reads the month of an address and falls back to this one", () => {
  expect(readMonth("1404-12")).toEqual({ year: 1404, month: 12 });
  for (const other of [undefined, "", "1404-13", "1404-0", "2026-1", "x"]) expect(readMonth(other)).toEqual({ year: 1405, month: 10 });
});

it("walks over the end of a year", () => {
  expect([moved({ year: 1405, month: 1 }, -1), moved({ year: 1404, month: 12 }, 1)]).toEqual([
    { year: 1404, month: 12 },
    { year: 1405, month: 1 },
  ]);
  expect(monthKey({ year: 1405, month: 1 })).toBe("1405-1");
  expect([begun({ year: 1405, month: 10 }), begun({ year: 1405, month: 11 })]).toEqual([true, false]);
});

it("names the month in Persian and its days in English", () => {
  expect(monthName({ year: 1405, month: 10 }, "fa")).toBe("دی ۱۴۰۵");
  expect(monthName({ year: 1405, month: 10 }, "en")).toBe("22 December to 20 January 2027");
});
