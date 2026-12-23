"use client";

import { CalendarClock } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { latin } from "@/lib/form";
import { formatter } from "@/lib/format";
import { paceOf } from "@/lib/pace";
import { DateField, TextField } from "./form-field";

type ScheduleProps = {
  initialHours: number;
  readyBy: string | null;
  steps: Parameters<typeof paceOf>[0];
  now: number;
};

/** Only estimates reach the browser. No unfinished change is sent to the server. */
export function GoalSchedule({ initialHours, readyBy, steps, now }: ScheduleProps) {
  const f = formatter(useLocale());
  const t = useTranslations("choices");
  const goal = useTranslations("goal");
  const [raw, setRaw] = useState(f.digits(initialHours));
  const [day, setDay] = useState(readyBy);
  const hours = Number(latin(raw));
  const valid = /^[0-9۰-۹٠-٩]{1,2}$/.test(raw) && hours >= 2 && hours <= 40;
  const saved = paceOf(steps, initialHours, readyBy, now);
  const next = valid ? paceOf(steps, hours, day, now) : null;
  const changed = hours !== initialHours || day !== readyBy;

  return (
    <>
      <TextField name="weekly_hours" label={goal("hours")} inputMode="numeric" required value={raw}
        pattern="[0-9۰-۹٠-٩]{1,2}" aria-invalid={!valid || undefined} onChange={event => {
          const input = event.currentTarget;
          const n = Number(latin(input.value));
          input.setCustomValidity(Number.isInteger(n) && n >= 2 && n <= 40 ? "" : t("hoursRange"));
          setRaw(input.value);
        }} />
      <DateField name="ready_by" label={t("readyBy")} hint={t("readyByHint")} defaultValue={readyBy} onValueChange={setDay} />
      <div role="status" aria-atomic="true" className="grid gap-2 rounded-lg border border-line bg-surface-2 p-4 text-sm leading-6">
        {!valid ? <p>{t("hoursRange")}</p> : next && saved ? (
          <>
            <p className="flex items-center gap-2 font-medium">
              <CalendarClock className="size-4 shrink-0" aria-hidden />
              {t(changed ? "preview" : "savedPace")}
            </p>
            <p>{t("ends", { hours: f.number(hours), date: f.date(next.ends) })}</p>
            {day ? (
              <p>{next.needed === undefined
                ? t("over")
                : t(next.needed <= hours ? "enough" : next.needed <= 40 ? "tight" : "tooSoon", {
                    n: f.number(next.needed), hours: f.number(hours), date: f.date(day),
                  })}</p>
            ) : null}
            {changed ? <p className="text-muted">{t("previous", { hours: f.number(initialHours), date: f.date(saved.ends) })}</p> : null}
          </>
        ) : <p>{t(steps.length ? "noWorkLeft" : "noEstimates")}</p>}
      </div>
    </>
  );
}
