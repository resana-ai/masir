import { fireEvent, render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ComponentProps } from "react";
import { expect, it, vi } from "vitest";
import en from "@/i18n/messages/en.json";
import fa from "@/i18n/messages/fa.json";
import { Brand } from "./brand";
import { Pager, choice, pageOf, param } from "./pager";
import { Disclosure, Facts, Section } from "./parts";
import { ProductGuide } from "./product-guide";
import { Status } from "./status";
import { ViewTabs } from "./view-tabs";

vi.mock("@/i18n/navigation", () => ({ Link: (props: ComponentProps<"a">) => <a {...props} /> }));
vi.mock("next-intl/server", async () => {
  const { createTranslator } = await import("next-intl");
  const { default: messages } = await import("@/i18n/messages/en.json");
  return {
    getLocale: async () => "en",
    getTranslations: async (namespace: "common" | "meta") => createTranslator({ locale: "en", messages, namespace }),
  };
});

it.each(["fa", "en"] as const)("opens the first %s guide step and lets the next expand independently", (locale) => {
  const { container } = render(<ProductGuide fa={locale === "fa"} />);
  const heading = screen.getByRole("heading", { level: 2 });
  expect(heading).toHaveTextContent(locale === "fa" ? /[آ-ی]/ : /[a-z]/i);
  expect(screen.getByRole("link")).toHaveAttribute("href", "/roles");
  const steps = Array.from(container.querySelectorAll("details"));
  expect(steps.length).toBeGreaterThanOrEqual(3);
  expect(steps.filter((step) => step.open)).toEqual([steps[0]]);
  const summary = steps[1]!.querySelector("summary")!;
  fireEvent.click(summary);
  expect(steps[1]!.open).toBe(true);
  expect(steps[0]!.open).toBe(true);
  fireEvent.click(summary);
  expect(steps[1]!.open).toBe(false);
});

it("keeps the organization separate from the product name and does not reuse a previous selection", async () => {
  const { rerender } = render(await Brand({ org: "North Studio" }));
  expect(screen.getByText(en.meta.name)).toBeVisible();
  expect(screen.getByText("North Studio")).toBeVisible();
  rerender(await Brand({}));
  expect(screen.queryByText("North Studio")).toBeNull();
  expect(screen.getByText(en.meta.name)).toBeVisible();
});

it("keeps the selected view addressable, including an unfamiliar view without a named icon", () => {
  const items = [
    { value: "saved", href: "?view=saved", label: "Personal" },
    { value: "custom-view", href: "?view=custom-view", label: "All" },
  ];
  render(<ViewTabs label="Views" items={items} current="saved" />);
  expect(screen.getByRole("navigation", { name: "Views" })).toBeVisible();
  expect(screen.getByRole("link", { current: "page" })).toHaveAttribute("href", "?view=saved");
  expect(screen.getByRole("link", { name: "All" })).not.toHaveAttribute("aria-current");
});

it("keeps an editable detail hidden until requested and identifies both the label and its value", () => {
  render(<Section title="Summary" description="Only you" actions={<button>Edit</button>}>
    <Disclosure title="Details" description="Current selection">
      <Facts items={[["Name", "North Studio"], ["Count", 0]]} />
    </Disclosure>
  </Section>);
  const opener = screen.getByText("Details");
  expect(opener.closest("details")).not.toHaveAttribute("open");
  fireEvent.click(opener);
  expect(screen.getByRole("button", { name: "Edit" })).toBeVisible();
  expect(screen.getAllByRole("term").map((term) => term.textContent)).toEqual(["Name", "Count"]);
  expect(screen.getAllByRole("definition").map((value) => value.textContent)).toEqual(["North Studio", "0"]);
});

it("labels known and unfamiliar states in a Persian view", () => {
  render(<NextIntlClientProvider locale="fa" messages={fa} timeZone="UTC">
    <Status value="active" />
    <Status value="future_status" />
  </NextIntlClientProvider>);
  expect(screen.getByText(fa.status.active)).toBeVisible();
  expect(screen.getByText("future_status")).toBeVisible();
});

it("reads the first supplied filter only, treating an empty string as no filter", () => {
  expect(param({ q: ["rain", "sun"] }, "q")).toBe("rain");
  expect(param({ q: "" }, "q")).toBeUndefined();
  expect(param({}, "q")).toBeUndefined();
});

it("retains repeatable filters and avoids stale or redundant page parameters", async () => {
  const path = "/roles";
  const params = { page: "9", tag: ["first", "second"], q: "A & B", other: undefined };
  const { unmount } = render(await Pager({ path, params, page: 2, pages: 3 }));
  const [prev, next] = screen.getAllByRole("link");
  const filtered = path + "?tag=first&tag=second&q=A+%26+B";
  expect(prev).toHaveAttribute("href", filtered);
  expect(next).toHaveAttribute("href", filtered + "&page=3");
  unmount();
  const last = render(await Pager({ path, params: {}, page: 2, pages: 2 }));
  expect(screen.getByRole("link")).toHaveAttribute("href", path);
  last.unmount();
  render(await Pager({ path, params: {}, page: 1, pages: 2 }));
  expect(screen.getByRole("link")).toHaveAttribute("href", path + "?page=2");
  expect(await Pager({ path, params, page: 1, pages: 1 })).toBeNull();
});

it("accepts only a bounded positive page and a known sort choice", () => {
  for (const page of ["", "0", "-2", "3.2", "10000", "all"]) expect(pageOf({ page })).toBe(1);
  expect(pageOf({ page: ["9999", "20000"] })).toBe(9999);
  expect(choice({ order: "new" }, "order", ["old", "new"])).toBe("new");
  expect(choice({ order: "first" }, "order", ["old", "new"])).toBeUndefined();
});
