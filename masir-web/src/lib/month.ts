import { isoToJalali, jalaliToIso, todayIsoInTehran } from "@resana/ui/jalali";

export interface Month {
  year: number;
  month: number;
}

/** The Jalali month of an address like `1405-10`, or this month. */
export function readMonth(value: string | undefined): Month {
  const found = /^(1[345]\d\d)-(1[0-2]|[1-9])$/.exec(value ?? "");
  if (found) return { year: Number(found[1]), month: Number(found[2]) };
  const { jy: year, jm: month } = isoToJalali(todayIsoInTehran());
  return { year, month };
}

export const moved = ({ year, month }: Month, by: 1 | -1): Month => {
  const all = year * 12 + month - 1 + by;
  return { year: Math.floor(all / 12), month: (all % 12) + 1 };
};

export const monthKey = ({ year, month }: Month) => `${year}-${month}`;

/** Whether the month has begun. */
export const begun = (one: Month) => jalaliToIso(one.year, one.month, 1) <= todayIsoInTehran();

/** "دی ۱۴۰۵"; in English the days it covers. */
export function monthName({ year, month }: Month, locale: string): string {
  const day = (iso: string, options: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(locale === "fa" ? "fa-IR" : "en-GB", { timeZone: "UTC", ...options }).format(new Date(`${iso}T12:00:00Z`));
  const first = jalaliToIso(year, month, 1);
  if (locale === "fa") return `${day(first, { month: "long" })} ${day(first, { year: "numeric" }).replace(/[^۰-۹]/g, "")}`;
  const following = moved({ year, month }, 1);
  const last = new Date(Date.parse(`${jalaliToIso(following.year, following.month, 1)}T12:00:00Z`) - 86_400_000).toISOString().slice(0, 10);
  return `${day(first, { day: "numeric", month: "long" })} to ${day(last, { day: "numeric", month: "long", year: "numeric" })}`;
}
