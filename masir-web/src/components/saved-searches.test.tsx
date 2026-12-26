import { act, fireEvent, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import en from "@/i18n/messages/en.json";
import { renderUI } from "@/test/intl";

const { query, saveResource, studyThisWeek, keepSearch, forgetSearch, toast } = vi.hoisted(() => ({
  query: { now: "" },
  saveResource: vi.fn(),
  studyThisWeek: vi.fn(),
  keepSearch: vi.fn(),
  forgetSearch: vi.fn(),
  toast: vi.fn(),
}));
vi.mock("next/navigation", () => ({ useSearchParams: () => new URLSearchParams(query.now) }));
vi.mock("@/i18n/navigation", () => ({ Link: "a", getPathname: ({ href, locale }: { href: string; locale: string }) => `/${locale}${href}` }));
vi.mock("@/lib/mutations", () => ({ saveResource, studyThisWeek, keepSearch, forgetSearch }));
vi.mock("@resana/ui/toast", () => ({ toast }));

import { CourseMenu } from "./course-menu";
import { SavedSearches, searchOf } from "./saved-searches";

beforeEach(() => {
  vi.clearAllMocks();
  query.now = "";
  for (const action of [saveResource, studyThisWeek, keepSearch, forgetSearch]) action.mockResolvedValue({ ok: true });
});

it("a search is its filters, without the page, the picked courses and empty fields", () => {
  expect(searchOf(new URLSearchParams("q=sql&page=3&pick=a&pick=b&level=&format=video"))).toBe("format=video&q=sql");
});

it("offers to keep a new search and marks the one that is open", async () => {
  query.now = "q=sql&page=2";
  const { unmount } = renderUI(<SavedSearches searches={[]} />, "en");
  fireEvent.change(screen.getByLabelText(en.searches.name, { exact: false }), { target: { value: "Databases" } });
  await act(async () => fireEvent.click(screen.getByText(en.searches.keep)));
  const form = keepSearch.mock.lastCall![0] as FormData;
  expect([form.get("name"), form.get("query")]).toEqual(["Databases", "q=sql"]);
  unmount();
  renderUI(<SavedSearches searches={[{ id: "s1", name: "Databases", query: "q=sql" }]} />, "en");
  expect(screen.getByText("Databases").closest("a")).toHaveAttribute("aria-current", "true");
  expect(screen.queryByText(en.searches.keep)).not.toBeInTheDocument();
});

it("shows nothing before there is a search", () => {
  renderUI(<SavedSearches searches={[]} />, "en");
  expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
  expect(screen.queryByRole("list")).not.toBeInTheDocument();
});

it("a course is put in this week from the list, and a refusal is told", async () => {
  renderUI(<CourseMenu id="c1" title="SQL" saved={false} />, "en");
  const pick = async () => {
    fireEvent.keyDown(screen.getByRole("button", { name: /SQL/ }), { key: "Enter" });
    await act(async () => fireEvent.click(await screen.findByText(en.courseMenu.toWeek)));
  };
  await pick();
  const form = studyThisWeek.mock.lastCall![0] as FormData;
  expect([form.get("resource_id"), form.get("title")]).toEqual(["c1", "SQL"]);
  expect(toast).toHaveBeenLastCalledWith({ title: en.courseMenu.inWeek, tone: "success" });
  studyThisWeek.mockResolvedValue({ ok: false, error: { title: "The week is closed" } });
  await pick();
  expect(toast).toHaveBeenLastCalledWith({ title: "The week is closed", description: undefined, tone: "danger" });
});
