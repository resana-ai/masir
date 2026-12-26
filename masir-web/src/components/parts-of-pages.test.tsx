import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { NextIntlClientProvider } from "next-intl";
import { expect, it, vi } from "vitest";
import fa from "@/i18n/messages/fa.json";
import { TimeField } from "./form-field";
import { LevelField, LevelMark } from "./level-field";
import { choice, pageOf, Pager, param } from "./pager";
import { Trend } from "./trend";

vi.mock("@/i18n/navigation", () => ({ Link: "a" }));
vi.mock("next-intl/server", () => ({
  getLocale: async () => "fa",
  getTranslations: async () => (key: string, values?: Record<string, string>) => (values ? `${key} ${Object.values(values).join("/")}` : key),
}));

const persian = (node: React.ReactNode) =>
  render(
    <NextIntlClientProvider locale="fa" messages={fa} timeZone="Asia/Tehran">
      {node}
    </NextIntlClientProvider>,
  );

it("tells what the chosen level means", async () => {
  persian(<LevelField name="level" label="پایتون" statements={["هیچ", "کمی", "کار با راهنما", "بدون کمک", "استاد"]} defaultValue={1} />);
  expect(screen.getByText("کمی")).toBeInTheDocument();
  await userEvent.click(screen.getAllByRole("radio")[3]!);
  expect(screen.getByText("بدون کمک")).toBeInTheDocument();
  expect(screen.queryByText("کمی")).not.toBeInTheDocument();
});

it("asks for a level when none is chosen", () => {
  persian(<LevelField name="level" label="پایتون" statements={["a", "b", "c", "d", "e"]} />);
  expect(screen.getByText(fa.levels.choose)).toBeInTheDocument();
});

it("reads a level mark aloud", () => {
  persian(<LevelMark level={1} needed={3} />);
  expect(screen.getByRole("img")).toHaveAccessibleName(/۱.*۳/);
});

it("offers times of the day in 24 hours with Persian digits", () => {
  persian(<TimeField name="time" label="ساعت" defaultValue="21:05:00" />);
  const box = screen.getByRole("combobox");
  expect(box).toHaveValue("21:05");
  expect(screen.getByRole("option", { name: "۲۱:۰۵" })).toBeInTheDocument();
  expect(box.textContent).not.toMatch(/AM|PM|\d/);
});

const day = (n: number, value: number) => ({ at: `2026-12-${String(n).padStart(2, "0")}T08:00:00Z`, value });

it("draws a trend only from two measurements on", () => {
  const props = { target: 70, label: "روند", empty: "هنوز نه", locale: "fa" };
  const { rerender } = render(<Trend {...props} points={[day(1, 10)]} />);
  expect(screen.getByText("هنوز نه")).toBeInTheDocument();
  rerender(<Trend {...props} points={[day(1, 10), day(3, 40)]} />);
  expect(screen.getByRole("img")).toHaveAccessibleName(/۱۰.*۴۰/);
});

it("takes only what is allowed from the address", () => {
  expect(pageOf({ page: "3" })).toBe(3);
  for (const page of ["0", "-1", "x", "1.5", "99999"]) expect(pageOf({ page })).toBe(1);
  expect(param({ q: ["a", "b"] }, "q")).toBe("a");
  expect(param({ q: "" }, "q")).toBeUndefined();
  expect(choice({ view: "resolved" }, "view", ["pending", "resolved"])).toBe("resolved");
  expect(choice({ view: "drop table" }, "view", ["pending", "resolved"])).toBeUndefined();
});

it("keeps the filters when it turns the page", async () => {
  render(await Pager({ path: "/roles", params: { q: "data", page: "2" }, page: 2, pages: 3 }));
  const [back, on] = screen.getAllByRole("link");
  expect(back).toHaveAttribute("href", "/roles?q=data");
  expect(on).toHaveAttribute("href", "/roles?q=data&page=3");
  expect(await Pager({ path: "/roles", params: {}, page: 1, pages: 1 })).toBeNull();
});
