import { fireEvent } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import GoalPage from "@/app/[locale]/(app)/goals/[id]/page";
import { formatter } from "@/lib/format";
import { createGoal, updateGoal } from "@/lib/mutations";
import { MESSAGES, renderUI, settled, translator } from "@/test/intl";

const fixture = vi.hoisted(() => ({ call: vi.fn(), get: vi.fn(), goal: vi.fn(), locale: "en" as "fa" | "en" }));
vi.mock("next/cache", () => ({ refresh: vi.fn() }));
vi.mock("next-intl/server", () => ({
  getLocale: async () => fixture.locale,
  setRequestLocale: vi.fn(),
  getTranslations: async (name: string) => translator(name, fixture.locale),
}));
vi.mock("@/i18n/navigation", () => ({ getPathname: vi.fn() }));
vi.mock("@/lib/session", () => ({ getMe: vi.fn() }));
vi.mock("@/lib/api/raw", () => ({ call: fixture.call }));
vi.mock("@/lib/api/client", () => ({ api: async () => ({ GET: fixture.get }) }));
vi.mock("@/app/[locale]/(app)/goals/[id]/goal", () => ({ getGoal: fixture.goal }));
vi.mock("@/app/[locale]/(app)/goals/[id]/head", () => ({ GoalHead: () => null }));
vi.mock("@/components/opportunities", () => ({ Opportunities: () => null }));
vi.mock("@/components/trend", () => ({ Trend: () => null }));
vi.mock("@/components/app-link", () => ({ AppLink: () => null }));

const id = "b2b05bb0-b723-4e2c-820d-7d75baf82b94";
const response = { ok: true, status: 200 };
function data(fields: Record<string, string>) {
  const form = new FormData();
  for (const [key, value] of Object.entries(fields)) form.set(key, value);
  return form;
}

describe.each(["en", "fa"] as const)("goal settings in %s", (locale) => {
  beforeEach(() => {
    fixture.locale = locale;
    fixture.call.mockReset().mockResolvedValue({ response });
  });

  it("keeps the saved fractional target when editing only the course budget", async () => {
    const goal = {
      id, status: "active", target_readiness: 0.735, weekly_hours: 10, ready_by: null, reason: "New role",
      learning: { max_price: 500_000, language: "en", formats: ["video"] },
    };
    fixture.goal.mockResolvedValue(goal);
    const report = { target_readiness: goal.target_readiness, readiness_percentage: 45, covered_skills_count: 2, total_required_skills: 5, sample_size: 100 };
    fixture.get.mockImplementation(async (path: string) => ({ response, data: path.endsWith("/readiness") ? report : [] }));
    const page = await GoalPage({ params: Promise.resolve({ locale, id }), searchParams: Promise.resolve({}) });
    const { container } = renderUI(<>{await settled(page)}</>, locale);
    const target = container.querySelector<HTMLSelectElement>('select[name="target"]')!;
    expect(target.selectedOptions[0]).toHaveTextContent(formatter(locale).percent(0.735, 1));
    const form = target.form!;
    fireEvent.change(form.querySelector('[name="max_price"]')!, { target: { value: "٠" } });
    expect(await updateGoal(new FormData(form))).toMatchObject({ ok: true });
    const first = fixture.call.mock.calls[0]![2].body;
    expect(first).not.toHaveProperty("target_readiness");
    expect(first.learning).toEqual({ language: "en", max_price: 0, formats: ["video"] });
    fireEvent.change(target, { target: { value: "80" } });
    expect(await updateGoal(new FormData(form))).toMatchObject({ ok: true });
    expect(fixture.call.mock.calls[1]![2].body.target_readiness).toBe(0.8);
  });

  it("edits weekly capacity without resetting the readiness target to 70 percent", async () => {
    expect(await updateGoal(data({ goal_id: id, weekly_hours: "۶" }))).toMatchObject({ ok: true });
    expect(fixture.call.mock.calls[0]![2].body).toEqual({ weekly_hours: 6 });
  });

  it("validates the budget before writing skill ratings or changing existing preferences", async () => {
    for (const price of ["۲۵۰٬۰۰۰ تومان", "12.7", "۱٫۵", "1e6", "2,50", "-1", "1000000001"]) {
      const form = data({ role_id: id, goal_id: id, level_writing: "3", target: "70", weekly_hours: "۱۲", reason: "New role", max_price: price });
      for (const save of [createGoal, updateGoal]) {
        expect(await save(form)).toMatchObject({
          ok: false, error: { status: 422, title: MESSAGES[locale].errors.invalid, fields: { max_price: expect.any(String) } },
        });
      }
    }
    expect(fixture.call).not.toHaveBeenCalled();
  });

  it("distinguishes a blank budget from free courses and grouped prices", async () => {
    const form = data({ goal_id: id, weekly_hours: "۱۰", target: "۸۰", reason: "", max_price: "" });
    for (const [input, price] of [["", null], ["۰", 0], ["۱٬۰۰۰٬۰۰۰", 1_000_000], ["250,000", 250_000]] as const) {
      form.set("max_price", input);
      expect(await updateGoal(form)).toMatchObject({ ok: true });
      expect(fixture.call.mock.lastCall![2].body.learning.max_price).toBe(price);
    }
  });

  it("does not truncate a time budget or silently ignore a malformed one", async () => {
    for (const weekly_hours of ["2.5", "۴٫۵", "۴۱", "1", "۲ ساعت"]) {
      const form = data({ goal_id: id, role_id: id, level_writing: "3", weekly_hours });
      for (const save of [createGoal, updateGoal]) {
        expect(await save(form)).toMatchObject({ ok: false, error: { fields: { weekly_hours: expect.any(String) } } });
      }
    }
    expect(fixture.call).not.toHaveBeenCalled();
  });
});
