import { beforeEach, describe, expect, it, vi } from "vitest";
import { MESSAGES, translator } from "@/test/intl";
import { createRoadmap, editMilestone, finishTask } from "./mutations";

const fixture = vi.hoisted(() => ({ call: vi.fn(), locale: "en" as "en" | "fa" }));
vi.mock("next/cache", () => ({ refresh: vi.fn() }));
vi.mock("next-intl/server", () => ({
  getLocale: async () => fixture.locale,
  getTranslations: async (name: string) => translator(name, fixture.locale),
}));
vi.mock("@/i18n/navigation", () => ({ getPathname: vi.fn() }));
vi.mock("./session", () => ({ getMe: vi.fn() }));
vi.mock("./api/raw", () => ({ call: fixture.call }));
vi.mock("./api/client", () => ({ isProblem: () => false, problemCode: () => undefined }));

function form(fields: Record<string, string>) {
  const data = new FormData();
  for (const [key, value] of Object.entries(fields)) data.set(key, value);
  return data;
}

const week = { year: "1406", week: "2", task_id: "research" };
const milestone = { roadmap_id: "course", milestone_id: "research", title: "Interview", description: "Compare notes" };

describe.each(["fa", "en"] as const)("learning plan inputs in %s", (locale) => {
  beforeEach(() => {
    fixture.locale = locale;
    fixture.call.mockReset().mockResolvedValue({ response: { status: 200, ok: true } });
  });

  const invalid = (field: string) => ({
    ok: false,
    error: { status: 422, title: MESSAGES[locale].errors.invalid, fields: { [field]: expect.any(String) } },
  });

  it("keeps the task pending and note available until a mistyped duration is corrected", async () => {
    const data = form({ ...week, note: "Keep my notes" });
    for (const value of ["۱۵ دقیقه", "2.5", "٢٫٥", "۱ ۲", "0", "۶٬۰۰۱", "3e2"]) {
      data.set("actual_minutes", value);
      expect(await finishTask(data)).toMatchObject(invalid("actual_minutes"));
    }
    expect(fixture.call).not.toHaveBeenCalled();
    data.set("actual_minutes", "۱۵");
    expect(await finishTask(data)).toMatchObject({ ok: true });
    expect(fixture.call).toHaveBeenCalledOnce();
    expect(fixture.call.mock.lastCall![2].body).toMatchObject({ actual_minutes: 15, status: "completed", note: "Keep my notes" });
  });

  it("uses the task estimate for a blank only and retains both minute boundaries", async () => {
    for (const [input, minutes] of [["", null], ["١", 1], ["۶٬۰۰۰", 6000]] as const) {
      await finishTask(form({ ...week, actual_minutes: input }));
      expect(fixture.call.mock.lastCall![2].body.actual_minutes).toBe(minutes);
    }
    await finishTask(form({ ...week, status: "skipped" }));
    expect(fixture.call.mock.lastCall![2].body).toMatchObject({ actual_minutes: null, status: "skipped" });
  });

  it("rejects invalid milestone estimates together with the text edit until the whole range is valid", async () => {
    const data = form({ ...milestone, estimated_hours_min: "۴", estimated_hours_max: "۶" });
    for (const [field, bad] of [
      ["estimated_hours_min", "۲٫۵"], ["estimated_hours_min", "0"], ["estimated_hours_max", "۱۰ ساعت"],
      ["estimated_hours_max", "5.9"], ["estimated_hours_max", "۲"], ["estimated_hours_max", "1,2"],
      ["estimated_hours_min", ""], ["estimated_hours_max", ""],
    ] as const) {
      const previous = data.get(field) as string;
      data.set(field, bad);
      expect(await editMilestone(data)).toMatchObject(invalid(field));
      data.set(field, previous);
    }
    expect(fixture.call).not.toHaveBeenCalled();
    await editMilestone(data);
    expect(fixture.call.mock.lastCall![2].body).toEqual({
      title: milestone.title, description: milestone.description, estimated_hours_min: 4, estimated_hours_max: 6,
    });
  });

  it("does not silently start a longer roadmap for an invalid week cap", async () => {
    for (const max_weeks of ["۲ هفته", "۰", "۱۰۵", "1.5", "1,4", "2e1"]) {
      expect(await createRoadmap(form({ goal_id: "goal", max_weeks }))).toMatchObject(invalid("max_weeks"));
    }
    expect(fixture.call).not.toHaveBeenCalled();
  });

  it("keeps the hours unchanged if a required milestone field contains only spaces", async () => {
    for (const field of ["title", "description"]) {
      const data = form({ ...milestone, [field]: "   ", estimated_hours_min: "1", estimated_hours_max: "4" });
      expect(await editMilestone(data)).toMatchObject(invalid(field));
    }
    expect(fixture.call).not.toHaveBeenCalled();
  });

  it("leaves a blank roadmap horizon unset and accepts the full allowed range", async () => {
    for (const max_weeks of ["", "١", "۱۰۴"]) {
      await createRoadmap(form({ goal_id: "goal", max_weeks }));
    }
    expect(fixture.call.mock.calls[0]![2].body.options).not.toHaveProperty("max_weeks");
    expect(fixture.call.mock.calls[1]![2].body.options.max_weeks).toBe(1);
    expect(fixture.call.mock.calls[2]![2].body.options.max_weeks).toBe(104);
  });
});
