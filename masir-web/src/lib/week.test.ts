import { describe, expect, it } from "vitest";
import { readWeek, shift, thisWeek, weekOf, weeksBetween, weekStart } from "./week";

describe("Iranian weeks", () => {
  // the same dates as masir_api.utils.jalali.get_jalali_week_info
  it.each([
    ["2025-03-21", 1404, 1], // 1 Farvardin 1404, a Friday
    ["2025-03-15", 1404, 1], // the Saturday of that week is still in Esfand
    ["2025-03-22", 1404, 2],
    ["2026-03-21", 1405, 1], // 1 Farvardin 1405, a Saturday
    ["2026-03-20", 1404, 53],
    ["2026-12-23", 1405, 40],
    ["2027-03-20", 1406, 1],
  ])("%s is week %i-%i", (iso, year, week) => {
    expect(weekOf(iso)).toEqual({ year, week });
  });

  it("starts on Saturday and crosses the new year", () => {
    expect(weekStart({ year: 1405, week: 40 })).toBe("2026-12-19");
    expect(shift({ year: 1404, week: 53 }, 1)).toEqual({ year: 1405, week: 1 });
    expect(shift({ year: 1405, week: 1 }, -1)).toEqual({ year: 1404, week: 53 });
    expect(weeksBetween({ year: 1404, week: 53 }, { year: 1405, week: 3 })).toBe(3);
  });

  it("knows today in Tehran, which is ahead of UTC", () => {
    expect(thisWeek(new Date("2026-12-25T21:00:00Z"))).toEqual({ year: 1405, week: 41 }); // already Saturday there
  });

  it("reads a week from the address and refuses what is not one", () => {
    expect(readWeek("1405", "40")).toEqual({ year: 1405, week: 40 });
    for (const [year, week] of [["1405", "0"], ["1405", "54"], ["2026", "3"], ["1405", "x"], [undefined, "4"], ["1405", undefined]]) {
      expect(readWeek(year, week)).toBeNull();
    }
  });
});
