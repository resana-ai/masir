import { describe, expect, it } from "vitest";
import { paceOf } from "./pace";

const step = (status: "not_started" | "in_progress" | "completed" | "skipped", min: number, max: number, done = 0) => ({ status, estimated_hours_min: min, estimated_hours_max: max, completion_percentage: done });
const now = Date.parse("2026-12-26T00:00:00Z");

describe("the pace of a goal", () => {
  it("counts only what is open", () => {
    const pace = paceOf([step("completed", 50, 90), step("skipped", 9, 9), step("in_progress", 20, 40, 50), step("not_started", 10, 20)], 10, null, now);
    expect(pace).toEqual({ min: 20, max: 40, ends: "2027-01-23T00:00:00.000Z" });
  });
  it("says how many hours a week the wished day takes", () => {
    expect(paceOf([step("not_started", 20, 40)], 5, "2027-01-23", now)).toMatchObject({ weeks: 4, needed: 10 });
  });
  it("promises nothing once the day is over, or when nothing is left", () => {
    expect(paceOf([step("not_started", 20, 40)], 5, "2026-12-01", now)).toMatchObject({ weeks: 0, needed: undefined });
    expect(paceOf([step("completed", 20, 40)], 5, "2027-01-23", now)).toBeNull();
  });
});
