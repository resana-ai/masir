import { fireEvent, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { MESSAGES, renderUI } from "@/test/intl";
import { formatter } from "@/lib/format";
import { GoalSchedule } from "./goal-schedule";

vi.mock("@resana/ui/date-picker", () => ({
  DatePicker: ({ name, value, onChange }: { name: string; value: string | null; onChange: (v: string | null) => void }) =>
    <input aria-label="date" name={name} value={value ?? ""} onChange={event => onChange(event.target.value || null)} />,
}));

const now = Date.parse("2027-01-01T00:00:00Z");
const steps = [
  { status: "completed" as const, estimated_hours_min: 20, estimated_hours_max: 40, completion_percentage: 100 },
  { status: "in_progress" as const, estimated_hours_min: 20, estimated_hours_max: 40, completion_percentage: 50 },
];

it.each(["en", "fa"] as const)("previews the unsaved pace and a new target from remaining work (%s)", (locale) => {
  const f = formatter(locale);
  const messages = MESSAGES[locale].choices;
  renderUI(<form><GoalSchedule initialHours={10} readyBy={null} now={now} steps={steps} /></form>, locale);
  const live = screen.getByRole("status");
  expect(live).toHaveTextContent(f.date("2027-01-15T00:00:00Z"));
  fireEvent.change(document.querySelector<HTMLInputElement>('[name="weekly_hours"]')!, { target: { value: f.digits(5) } });
  expect(live).toHaveTextContent(f.date("2027-01-29T00:00:00Z"));
  expect(live).toHaveTextContent(f.date("2027-01-15T00:00:00Z"));
  const day = screen.getByLabelText("date");
  fireEvent.change(day, { target: { value: "2027-01-08" } });
  expect(live).toHaveTextContent(f.number(20));
  fireEvent.change(day, { target: { value: "2026-12-10" } });
  expect(live).toHaveTextContent(messages.over);
  fireEvent.change(day, { target: { value: "" } });
  expect(live).not.toHaveTextContent(messages.over);
  const hours = document.querySelector<HTMLInputElement>('[name="weekly_hours"]')!;
  fireEvent.change(hours, { target: { value: "0" } });
  expect(live).toHaveTextContent(messages.hoursRange);
  expect(hours.checkValidity()).toBe(false);
  expect(live).not.toHaveTextContent(f.date("2027-01-29T00:00:00Z"));
});
