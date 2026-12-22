"use client";

import { Badge } from "@resana/ui/badge";
import { Field } from "@resana/ui/field";
import { Input } from "@resana/ui/input";
import { SectionTitle } from "@resana/ui/section-title";
import { Search } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { ActionForm, SubmitButton } from "@/components/action-form";
import { TimeField } from "@/components/form-field";
import { MAX_CALENDAR, onlyTimes } from "@/lib/calendar-file";
import { formatter } from "@/lib/format";
import { checkCalendar } from "@/lib/mutations";
import { WEEKDAYS } from "@/lib/options";
import type { CalendarWeek } from "@/lib/types";

/** Reads the file here, sends only its times, and shows what they leave free. */
export function CalendarCheck({ goal }: { goal: string }) {
  const t = useTranslations("adapt");
  const days = useTranslations("reminders");
  const f = formatter(useLocale());
  const [ics, setIcs] = useState("");
  const [problem, setProblem] = useState<string>();
  const [weeks, setWeeks] = useState<CalendarWeek[]>([]);
  const read = async (file: File | undefined) => {
    setIcs("");
    setWeeks([]);
    const times = file && file.size < 20_000_000 ? onlyTimes(await file.text()) : null;
    if (!file) return setProblem(undefined);
    if (file.size >= 20_000_000 || (times && times.length > MAX_CALENDAR)) return setProblem(t("tooLarge"));
    if (!times) return setProblem(t("wrongFile"));
    setProblem(undefined);
    setIcs(times);
  };
  return (
    <div className="grid gap-5">
      <ActionForm action={checkCalendar} success={t("checked")} onSuccess={(result) => setWeeks(result.data ?? [])} className="grid gap-4">
        <input type="hidden" name="goal_id" value={goal} />
        <input type="hidden" name="ics" value={ics} />
        <Field label={t("choose")} error={problem} required>
          <Input type="file" accept=".ics,text/calendar" onChange={(event) => void read(event.target.files?.[0])} />
        </Field>
        <fieldset>
          <legend className="mb-2 text-sm font-medium">{t("weekdays")}</legend>
          <div className="flex flex-wrap gap-x-5 gap-y-1">
            {WEEKDAYS.map((day) => (
              <label key={day} className="inline-flex min-h-9 items-center gap-2 text-sm">
                <input type="checkbox" name="weekdays" value={day} defaultChecked={day !== 6} className="size-4 accent-current" />
                {days(`days.${day}`)}
              </label>
            ))}
          </div>
        </fieldset>
        <div className="grid grid-cols-2 gap-3">
          <TimeField name="start" label={t("start")} defaultValue="18:00" />
          <TimeField name="end" label={t("end")} defaultValue="21:00" />
        </div>
        <SubmitButton variant="outline" className="justify-self-start" disabled={!ics}>
          <Search aria-hidden /> {t("check")}
        </SubmitButton>
      </ActionForm>
      {weeks.length ? (
        <section aria-live="polite">
          <SectionTitle as="h3" className="mb-2 text-sm font-medium">{t("result")}</SectionTitle>
          <ul className="divide-y divide-line text-sm">
            {weeks.map((week) => (
              <li key={week.start_date} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <span>{t("week", { week: f.number(week.week_number), date: f.day(`${week.start_date}T12:00:00Z`) })}</span>
                <span className="flex items-center gap-3 text-muted">
                  {t("free")} {f.number(week.free_hours)} · {t("planned")} {f.number(week.planned_hours)}
                  <Badge tone="outline">{week.free_hours >= week.planned_hours ? t("enough") : t("short")}</Badge>
                </span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}
