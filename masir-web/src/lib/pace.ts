import { todayIsoInTehran } from "@resana/ui/jalali";
import type { Roadmap } from "./types";

const DAY = 86_400_000;
export interface Pace {
  /** Hours still open in the roadmap, from its own estimates. */
  min: number;
  max: number;
  /** Weeks to the wished day; undefined without one, 0 once it is over. */
  weeks?: number;
  /** Hours a week that would finish the longer estimate in time. */
  needed?: number;
  /** The day the longer estimate ends at the present hours a week. */
  ends: string;
}
type Step = Pick<NonNullable<Roadmap["milestones"]>[number], "status" | "estimated_hours_min" | "estimated_hours_max" | "completion_percentage">;

/** What is left of a roadmap against the day the person wishes to be ready. It is arithmetic, not a promise. */
export function paceOf(steps: Step[], weeklyHours: number, readyBy: string | null | undefined, now: number): Pace | null {
  let [min, max] = [0, 0];
  for (const one of steps) {
    if (one.status === "completed" || one.status === "skipped") continue;
    const left = 1 - one.completion_percentage / 100;
    min += one.estimated_hours_min * left;
    max += one.estimated_hours_max * left;
  }
  if (max <= 0 || weeklyHours <= 0) return null;
  const pace: Pace = { min: Math.ceil(min), max: Math.ceil(max), ends: new Date(now + (max / weeklyHours) * 7 * DAY).toISOString() };
  if (!readyBy) return pace;
  // A target is a calendar date. At any hour, this day next week is still a full week away.
  const today = todayIsoInTehran(new Date(now));
  const weeks = Math.max(0, (Date.parse(readyBy.slice(0, 10)) - Date.parse(today)) / (7 * DAY));
  return { ...pace, weeks: Math.floor(weeks), needed: weeks > 0 ? Math.ceil(max / weeks) : undefined };
}
