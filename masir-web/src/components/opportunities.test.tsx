import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { settled } from "@/test/intl";
import { OpportunityList, VitrinOffer } from "./opportunities";

const { GET, getLocale } = vi.hoisted(() => ({ GET: vi.fn(), getLocale: vi.fn() }));
vi.mock("@/lib/api/client", () => ({ api: async () => ({ GET }) }));
vi.mock("@/lib/api/server", () => ({ unwrap: (result: unknown) => result }));
vi.mock("next-intl/server", () => ({
  getLocale,
  getTranslations: async () => (key: string, values?: Record<string, string>) => (values ? `${key} ${Object.values(values).join("/")}` : key),
}));

const empty = { checked_at: "2026-12-23T08:00:00Z", openings: null, matched_openings: 0, skills: [], practice: null };

it.each([
  ["en", "/en/facts", "Writing forms, Oak Academy"],
  ["fa", "/facts", "Writing forms، Oak Academy"],
])("opens Vitrin in %s without passing a certificate or referring page", async (lang, path, label) => {
  GET.mockResolvedValueOnce({ url: "https://vitrin.test/facts" });
  getLocale.mockResolvedValueOnce(lang);
  render(await VitrinOffer({ certificate: { name: "Writing forms", teacher: "Oak Academy" } }));
  expect(GET).toHaveBeenLastCalledWith("/api/v1/goals/milestone-offer");
  const link = screen.getByRole("link", { name: "vitrin" });
  expect(link).toHaveAttribute("href", "https://vitrin.test" + path);
  expect(link).toHaveAttribute("rel", "noreferrer");
  expect(screen.getByText(label)).toBeVisible();
  expect(screen.getByText("certificateBody")).toBeVisible();
});

it("keeps the product prefix on the manual milestone link", async () => {
  GET.mockResolvedValueOnce({ url: "https://example.test/apps/vitrin/facts" });
  getLocale.mockResolvedValueOnce("en");
  render(await VitrinOffer({}));
  expect(screen.getByRole("link")).toHaveAttribute("href", "https://example.test/apps/vitrin/en/facts");
  expect(screen.getByText("vitrinBody")).toBeVisible();
});

it.each([null, "https://vitrin.test/facts?course=3", "https://vitrin.test/facts#title", "https://vitrin.test/resumes"])(
  "omits an unavailable or unexpected handoff %s",
  async (url) => {
    GET.mockResolvedValueOnce({ url });
    getLocale.mockResolvedValue("en");
    expect(await VitrinOffer({})).toBeNull();
  },
);

it("shows nothing when no product answered", async () => {
  expect(await OpportunityList({ data: empty, locale: "en" })).toBeNull();
});

it("shows only the products that answered, with their counts and exact pages", async () => {
  const data = {
    ...empty,
    openings: {
      count: 7,
      more: false,
      newest_at: "2026-12-22T08:00:00Z",
      url: "https://jaryan.test/jobs?q=x",
      skills: [{ skill_id: "1", skill_name_fa: "پایتون", skill_name_en: "Python", count: 5 }],
    },
    skills: [
      { skill_id: "1", skill_name_fa: "پایتون", skill_name_en: "Python", tests: { count: 100, more: true, url: "https://tavan.test/tests?q=Python" }, mentors: null },
    ],
  };
  render(await settled(await OpportunityList({ data, locale: "en" })));
  expect(screen.getByText("named Python/5/7")).toBeInTheDocument();
  expect(screen.getAllByRole("link").map((link) => link.getAttribute("href"))).toEqual(["https://jaryan.test/jobs?q=x", "https://tavan.test/tests?q=Python"]);
  expect(screen.getByRole("link", { name: /tests atLeast 100/ })).toBeInTheDocument();
  expect(screen.queryByText("practice")).not.toBeInTheDocument();
});

it("does not say there are openings when there are none", async () => {
  const openings = { count: 0, more: false, newest_at: null, url: "https://jaryan.test/jobs?q=x", skills: [] };
  render(await settled(await OpportunityList({ data: { ...empty, openings }, locale: "fa" })));
  expect(screen.getByText("openingsNone")).toBeInTheDocument();
  expect(screen.queryByRole("link")).not.toBeInTheDocument();
});

it.each(["en", "fa"])("keeps alert history distinct from an unavailable listing service in %s", async (locale) => {
  const data = { ...empty, matched_openings: 1 };
  render(await settled(await OpportunityList({ data, locale })));
  expect(screen.getByRole("heading", { name: "alertHistory" })).toBeVisible();
  expect(screen.getByText("matchedOne")).toBeVisible();
  expect(screen.getByText("openingsUnavailable")).toBeVisible();
  expect(screen.queryByText("openingsNone")).not.toBeInTheDocument();
  expect(screen.queryByRole("link")).not.toBeInTheDocument();
});

it("distinguishes verified matches and practice history from zero current openings", async () => {
  const data = {
    ...empty, matched_openings: 2,
    openings: { count: 0, more: false, newest_at: null, url: "https://jaryan.test/jobs", skills: [] },
    practice: { url: "https://sohbat.test/practice", completed: 1, last_at: "2026-12-23T01:00:00Z" },
  };
  render(await settled(await OpportunityList({ data, locale: "en" })));
  expect(screen.getByText("matched 2")).toBeVisible();
  expect(screen.getByText("openingsNone")).toBeVisible();
  expect(screen.queryByText("openingsUnavailable")).not.toBeInTheDocument();
  expect(screen.getByText(/^practisedOne /)).toBeVisible();
  expect(screen.getByRole("link")).toHaveAttribute("href", data.practice.url);
});
