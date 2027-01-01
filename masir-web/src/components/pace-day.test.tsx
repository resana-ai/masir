import { screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { formatter } from "@/lib/format";
import { paceOf } from "@/lib/pace";
import { createTranslator } from "next-intl";
import { MESSAGES, renderUI } from "@/test/intl";
import { GoalSchedule } from "./goal-schedule";

vi.mock("@resana/ui/date-picker", () => ({
  DatePicker: ({ name, value }: { name: string; value: string }) => <input name={name} value={value} readOnly />,
}));

const steps = [{ status: "not_started" as const, estimated_hours_min: 12, estimated_hours_max: 20, completion_percentage: 0 }];

it.each(["en", "fa"] as const)("shows enough time when the estimated end falls on the chosen day (%s)", (locale) => {
  const now = Date.parse("2029-12-31T14:00:00Z");
  const target = "2030-01-07";
  const f = formatter(locale);
  const t = createTranslator({ locale, messages: MESSAGES[locale], namespace: "choices" });
  renderUI(<GoalSchedule initialHours={20} readyBy={target} now={now} steps={steps} />, locale);
  const status = screen.getByRole("status");
  expect(status).toHaveTextContent(t("ends", { hours: f.number(20), date: f.date(target) }));
  expect(status).toHaveTextContent(t("enough", { n: f.number(20), hours: f.number(20), date: f.date(target) }));
});

it("changes the count of full days at Tehran midnight rather than UTC midnight", () => {
  const pace = (time: string) => paceOf(steps, 20, "2030-01-07", Date.parse(time));
  expect(pace("2029-12-31T20:29:59Z")).toMatchObject({ weeks: 1, needed: 20 });
  expect(pace("2029-12-31T20:30:00Z")).toMatchObject({ weeks: 0, needed: 24 });
  expect(pace("2030-01-01T14:00:00Z")).toMatchObject({ weeks: 0, needed: 24 });
  expect(pace("2030-01-06T20:30:00Z")?.needed).toBeUndefined();
});
