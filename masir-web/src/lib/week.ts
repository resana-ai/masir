import { isoToJalali, jalaliToIso, jalaliWeekday, todayIsoInTehran } from "@resana/ui/jalali";

/** The Iranian week: Saturday to Friday. Week 1 of a Jalali year is the one that holds 1 Farvardin, as in the API. */
export interface Week {
  year: number;
  week: number;
}

const DAY = 86_400_000;
const days = (iso: string) => Date.parse(`${iso.slice(0, 10)}T00:00:00Z`) / DAY;
const plus = (iso: string, n: number) => new Date((days(iso) + n) * DAY).toISOString().slice(0, 10);

/** The Saturday on or before a calendar date. */
function saturday(iso: string): string {
  const { jy, jm, jd } = isoToJalali(iso);
  return plus(iso, -jalaliWeekday(jy, jm, jd));
}

/** The week that holds a calendar date. */
export function weekOf(iso: string): Week {
  const start = saturday(iso);
  const year = isoToJalali(plus(start, 6)).jy;
  return { year, week: (days(start) - days(saturday(jalaliToIso(year, 1, 1)))) / 7 + 1 };
}

/** The Saturday a week starts on, as an ISO date. */
export const weekStart = ({ year, week }: Week): string => plus(saturday(jalaliToIso(year, 1, 1)), (week - 1) * 7);

export const shift = (week: Week, by: number): Week => weekOf(plus(weekStart(week), by * 7));

export const thisWeek = (now?: Date): Week => weekOf(todayIsoInTehran(now));

/** Whole weeks from `from` to `to`; negative when `to` is earlier. */
export const weeksBetween = (from: Week, to: Week): number => (days(weekStart(to)) - days(weekStart(from))) / 7;

/** The week in the address, or null when it is not one. */
export function readWeek(year: string | undefined, week: string | undefined): Week | null {
  if (!/^1[34]\d\d$/.test(year ?? "") || !/^\d{1,2}$/.test(week ?? "")) return null;
  const asked = { year: Number(year), week: Number(week) };
  const real = asked.week >= 1 && asked.week <= 53 ? weekOf(weekStart(asked)) : null;
  return real && real.year === asked.year && real.week === asked.week ? asked : null;
}
