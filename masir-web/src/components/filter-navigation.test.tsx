import { act, fireEvent, screen } from "@testing-library/react";
import { useState } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MESSAGES, renderUI } from "@/test/intl";
import { FilterBar } from "./filter-bar";

const route = vi.hoisted(() => ({ query: "", replace: vi.fn() }));
vi.mock("@/i18n/navigation", () => ({
  usePathname: () => "/resources",
  useRouter: () => ({ replace: route.replace }),
}));
vi.mock("next/navigation", () => ({ useSearchParams: () => new URLSearchParams(route.query) }));

function Results() {
  const [, refresh] = useState(0);
  return (
    <>
      <FilterBar search="Search" selects={[
        { name: "format", label: "First", options: [{ value: "video", label: "video" }] },
        { name: "language", label: "Second", options: [{ value: "en", label: "en" }] },
      ]} />
      <button type="button" onClick={() => refresh(n => n + 1)}>Apply navigation</button>
    </>
  );
}

function navigate(query: string) {
  route.query = query;
  fireEvent.click(screen.getByText("Apply navigation"));
}

const type = (value: string) => fireEvent.change(screen.getByRole("searchbox"), { target: { value } });
const tick = () => act(() => { vi.advanceTimersByTime(400); });

beforeEach(() => {
  vi.useFakeTimers();
  route.query = "pick=course&q=Draft&page=3";
});
afterEach(() => {
  vi.useRealTimers();
  route.replace.mockReset();
});

describe.each(["en", "fa"] as const)("filter navigation in %s", (locale) => {
  const query = locale === "en" ? "Design" : "طراحی";
  const encoded = encodeURIComponent(query);

  it("takes the new URL as authoritative and cancels the previous unsubmitted search", () => {
    renderUI(<Results />, locale);
    type("Earlier draft");
    navigate("pick=course&q=" + encoded + "&format=video");
    tick();
    expect(screen.getByRole("searchbox")).toHaveValue(query);
    expect(route.replace).not.toHaveBeenCalled();
    fireEvent.change(screen.getByLabelText("Second"), { target: { value: "en" } });
    expect(route.replace).toHaveBeenCalledExactlyOnceWith("/resources?pick=course&q=" + encoded + "&format=video&language=en", { scroll: false });
  });

  it("preserves a newer edit while the previous search is loading", () => {
    renderUI(<Results />, locale);
    type("Ready");
    tick();
    expect(route.replace).toHaveBeenCalledExactlyOnceWith("/resources?pick=course&q=Ready", { scroll: false });
    type(query);
    navigate("pick=course&q=Ready");
    expect(screen.getByRole("searchbox")).toHaveValue(query);
    tick();
    expect(route.replace).toHaveBeenCalledTimes(2);
    expect(route.replace).toHaveBeenLastCalledWith("/resources?pick=course&q=" + encoded, { scroll: false });
  });

  it("combines a pending query with a filter and cancels the timer when clearing", () => {
    route.query += "&format=video";
    renderUI(<Results />, locale);
    type(query);
    fireEvent.change(screen.getByLabelText("Second"), { target: { value: "en" } });
    expect(route.replace).toHaveBeenCalledExactlyOnceWith("/resources?pick=course&q=" + encoded + "&format=video&language=en", { scroll: false });
    type("More");
    fireEvent.click(screen.getByRole("button", { name: MESSAGES[locale].common.clearFilters }));
    tick();
    expect(route.replace).toHaveBeenCalledTimes(2);
    expect(route.replace).toHaveBeenLastCalledWith("/resources?pick=course", { scroll: false });
    expect(screen.getByRole("searchbox")).toHaveValue("");
  });
});

it("retains a second filter selected before the first page response", async () => {
  let finish!: () => void;
  const response = new Promise<void>((resolve) => { finish = resolve; });
  route.replace.mockReturnValueOnce(response);
  renderUI(<Results />, "en");
  fireEvent.change(screen.getByLabelText("First"), { target: { value: "video" } });
  fireEvent.change(screen.getByLabelText("Second"), { target: { value: "en" } });
  await act(async () => { finish(); });
  expect(route.replace).toHaveBeenLastCalledWith("/resources?pick=course&q=Draft&format=video&language=en", { scroll: false });
});
