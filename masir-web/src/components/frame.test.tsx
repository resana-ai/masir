import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import en from "@/i18n/messages/en.json";
import fa from "@/i18n/messages/fa.json";
import { renderUI, settled, translator } from "@/test/intl";

const push = vi.fn();
let locale: "fa" | "en" = "fa";
vi.mock("@/i18n/navigation", () => ({ Link: "a", usePathname: () => "/goals", useRouter: () => ({ push }) }));
vi.mock("next-intl/server", () => ({ getLocale: async () => locale, getTranslations: async (name: string) => translator(name, locale) }));

import { CommandField, CommandPalette, copilotLabel } from "./command-palette";
import { chapters } from "./feature-chapters";
import { FeatureMenu } from "./feature-menu";
import { GuideBrowser } from "./guide-browser";
import { Disclosure, Facts, Section } from "./parts";
import { ProductGuide } from "./product-guide";
import { OpenResource, Price, ResourceRow } from "./resource-row";
import { Shell } from "./shell";
import { Status } from "./status";
import { ViewTabs } from "./view-tabs";

const copilot = { url: "https://core.test/copilot", org: "org_1" };
const links = [
  { href: "/goals", label: "هدف‌ها" },
  { href: "/week", label: "برنامهٔ هفته" },
];

beforeEach(() => {
  vi.clearAllMocks();
  locale = "fa";
});

it("the sidebar shows only what the person may do", () => {
  const { rerender } = renderUI(
    <Shell brand="مسیر" userName="سارا محمدی" access={{ admin: false, staff: false }}>
      صفحه
    </Shell>,
  );
  expect(screen.getAllByRole("link", { name: fa.shell.goals })[0]).toHaveAttribute("aria-current", "page");
  expect(screen.queryByRole("link", { name: fa.shell.programs })).toBeNull();
  expect(screen.queryByRole("link", { name: fa.shell.desk })).toBeNull();
  rerender(<div />);
  renderUI(
    <Shell brand="Masir" userName="Negar Karimi" access={{ admin: true, staff: true }} copilot={copilot}>
      page
    </Shell>,
    "en",
  );
  expect(screen.getAllByRole("link", { name: en.shell.programs }).length).toBeGreaterThan(0);
  expect(screen.getAllByRole("link", { name: en.shell.desk }).length).toBeGreaterThan(0);
  expect(screen.getAllByRole("link", { name: new RegExp(`^${copilotLabel("en")}`) })[0]).toHaveAttribute("href", expect.stringContaining("https://core.test/copilot"));
});

it("signs out with a form, so a link cannot do it", async () => {
  renderUI(
    <Shell brand="مسیر" userName="سارا" access={{ admin: false, staff: false }}>
      صفحه
    </Shell>,
  );
  await userEvent.click(screen.getByRole("button", { name: fa.shell.account }));
  const out = await screen.findByRole("menuitem", { name: fa.shell.signOut });
  expect(out.closest("form")).toHaveAttribute("method", "post");
});

it("the command menu opens by key, finds a page and goes there", async () => {
  render(<CommandPalette product="masir" locale="fa" links={links} onNavigate={push} />);
  await userEvent.keyboard("{Control>}k{/Control}");
  const field = await screen.findByRole("combobox");
  await waitFor(() => expect(field).toHaveFocus());
  await userEvent.keyboard("{ArrowDown}{ArrowUp}{ArrowUp}");
  expect(screen.getAllByRole("option")[1]).toHaveAttribute("aria-selected", "true");
  await userEvent.type(field, "هدف{Enter}");
  expect(push).toHaveBeenCalledWith("/goals");
  expect(screen.queryByRole("dialog")).toBeNull();
});

it("the command menu closes without doing anything", async () => {
  render(
    <>
      <CommandField locale="fa" copilot={false} />
      <CommandPalette product="masir" locale="fa" links={links} onNavigate={push} />
    </>,
  );
  const opener = screen.getByRole("button");
  await userEvent.click(opener);
  await userEvent.type(await screen.findByRole("combobox"), "zzz{Enter}");
  expect(screen.queryAllByRole("option")).toHaveLength(0);
  await userEvent.click(opener);
  await userEvent.keyboard("{Escape}");
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(opener).toHaveFocus();
  expect(push).not.toHaveBeenCalled();
});

it("opens Copilot only for a named workflow of a known workspace", async () => {
  const open = vi.spyOn(window, "open").mockReturnValue(null);
  render(
    <>
      <CommandField locale="en" copilot product="masir" />
      <CommandField locale="en" copilot compact />
      <CommandPalette product="masir" locale="en" links={[]} {...copilot} />
    </>,
  );
  await userEvent.click(screen.getAllByRole("button")[0]!);
  await userEvent.click((await screen.findAllByRole("option"))[0]!);
  expect(open).toHaveBeenCalledWith(expect.stringMatching(/^https:\/\/core\.test\/copilot/), "_blank", "noopener,noreferrer");
});

it("the feature menu leads to pages and to every guide", async () => {
  renderUI(<FeatureMenu />, "en");
  await userEvent.click(screen.getByRole("button", { name: "Learning path" }));
  const menu = await screen.findByRole("menu");
  expect(within(menu).getByRole("menuitem", { name: "How do we calculate?" })).toHaveAttribute("href", "/methodology");
  for (const chapter of chapters) expect(within(menu).getByText(chapter.en)).toBeInTheDocument();
});

it("the guide finds a topic in Persian however it is typed", async () => {
  window.HTMLElement.prototype.scrollIntoView = vi.fn();
  renderUI(<GuideBrowser title="راهنما" description="…" />);
  await userEvent.keyboard("/");
  const field = screen.getByRole("searchbox");
  expect(field).toHaveFocus();
  await userEvent.type(field, "منابع يادگيري{Enter}");
  expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent("منابع یادگیری");
  await userEvent.clear(field);
  await userEvent.type(field, "qqq");
  expect(screen.getByRole("status")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "پاک کردن" }));
  expect(field).toHaveValue("");
  await userEvent.click(screen.getByRole("button", { name: "گروه‌ها" }));
  expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent("گروه‌ها");
});

it("the first page explains the way in both languages", () => {
  const { container, rerender } = render(<ProductGuide fa />);
  expect(container.querySelectorAll("details")).toHaveLength(4);
  rerender(<ProductGuide fa={false} />);
  expect(screen.getByRole("link", { name: "See the roles" })).toHaveAttribute("href", "/roles");
});

const resource = {
  id: "r1", title: "Tour of Go", provider_name: "Go", format: "interactive", language: "en", level: "beginner", duration_hours: 3, is_free: true,
  price_toman: 0, price_usd: null, community_rating: 4.5, ratings_count: 2, is_affiliate: true, status: "active", access_label: "limited", url: "https://go.dev",
};

it("a resource row says what is known and nothing else", async () => {
  const { rerender } = render(await settled(await ResourceRow({ resource: resource as never })));
  expect(screen.getByRole("link", { name: "Tour of Go" })).toHaveAttribute("href", "/resources/r1");
  expect(screen.getByText(fa.resources.affiliate)).toBeInTheDocument();
  expect(screen.getByText(fa.resources.access.limited)).toBeInTheDocument();
  rerender(await settled(await ResourceRow({ resource: { ...resource, provider_name: null, duration_hours: null, community_rating: null, is_affiliate: false, access_label: "unchecked", status: "broken" } as never })));
  expect(screen.queryByText(fa.resources.access.limited)).toBeNull();
  expect(screen.getByText(fa.resources.state.broken)).toBeInTheDocument();
  rerender(await settled(await OpenResource({ url: resource.url })));
  expect(screen.getByRole("link")).toHaveAttribute("rel", expect.stringContaining("noopener"));
});

it("a price is free, a sum, or unknown", async () => {
  const price = async (one: object) => render(<p>{await Price({ resource: { is_free: false, price_toman: null, price_usd: null, ...one } })}</p>).container.textContent;
  expect(await price({ is_free: true })).toBe(fa.resources.free);
  expect(await price({ price_toman: 250_000 })).toContain("۲۵۰٬۰۰۰");
  expect(await price({ price_usd: 20 })).toContain("۲۰");
  expect(await price({})).toBe(fa.resources.priceUnknown);
});

it("small parts keep their meaning", () => {
  renderUI(
    <>
      <Section title="بخش" description="شرح" actions={<button>کار</button>}>
        <Facts items={[["ساعت", "۳"]]} />
      </Section>
      <Disclosure title="بیشتر" description="توضیح">
        درون
      </Disclosure>
      <Status value="active" />
      <Status value="brand-new" />
      <ViewTabs label="نما" current="a" items={[{ value: "a", label: "الف", href: "/a" }, { value: "b", label: "ب", href: "/b" }]} />
    </>,
  );
  expect(screen.getByRole("definition")).toHaveTextContent("۳");
  expect(screen.getByText(fa.status.active)).toBeInTheDocument();
  expect(screen.getByText("brand-new")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "الف" })).toHaveAttribute("aria-current", "page");
  expect(screen.getByRole("link", { name: "ب" })).not.toHaveAttribute("aria-current");
});
