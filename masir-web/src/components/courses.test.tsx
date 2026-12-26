import { render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import en from "@/i18n/messages/en.json";
import fa from "@/i18n/messages/fa.json";
import type { Resource } from "@/lib/types";
import { settled, translator } from "@/test/intl";

const GET = vi.fn();
let locale: "fa" | "en" = "fa";
vi.mock("next-intl/server", () => ({ getLocale: async () => locale, setRequestLocale: vi.fn(), getTranslations: async (name: string) => translator(name, locale) }));
vi.mock("@/i18n/navigation", () => ({ Link: "a", usePathname: () => "/", useRouter: () => ({ replace: vi.fn() }) }));
vi.mock("next/navigation", () => ({ useSearchParams: () => new URLSearchParams(), notFound: vi.fn(), redirect: vi.fn() }));
vi.mock("@/lib/api/client", () => ({ api: async () => ({ GET }) }));
vi.mock("@/lib/api/server", () => ({ unwrap: (answer: { data: unknown }) => answer.data }));
vi.mock("@/lib/mutations", () => ({ addExercise: vi.fn(), markExercise: vi.fn(), removeExercise: vi.fn() }));
vi.mock("./action-form", () => ({ useFieldError: () => undefined, ActionButton: ({ children, "aria-label": label }: { children: React.ReactNode; "aria-label"?: string }) => <button aria-label={label}>{children}</button> }));

import PathsPage from "@/app/[locale]/(app)/compare/page";
import ComparePage from "@/app/[locale]/(public)/resources/compare/page";
import { LabourMarket } from "./labour-market";
import { PracticeOf } from "./practice";
import { Length, Price, ResourceRow } from "./resource-row";

const id = (n: number) => `0c0e1a52-7f0a-4a59-9a55-0f5a9d3f1b1${n}`;
const course = (over: Partial<Resource>): Resource =>
  ({
    id: id(1),
    title: "پایتون",
    url: "https://site.example/a",
    provider_name: "کوئرا",
    provider_name_en: "Quera",
    language: "fa",
    format: "video",
    level: "beginner",
    access_label: "unchecked",
    is_affiliate: false,
    is_free: false,
    price_toman: 300_000,
    price_usd: null,
    duration_hours: 13,
    duration_minutes: 780,
    teacher: "سارا نمونه",
    source: "quera",
    source_rating: 4.5,
    source_ratings_count: 33,
    community_rating: null,
    ratings_count: 0,
    last_checked: "2026-12-23T08:00:00Z",
    status: "active",
    skill_ids: [],
    ...over,
  }) as Resource;

beforeEach(() => {
  vi.clearAllMocks();
  locale = "fa";
});

it("a row says the site, the teacher, the day it was read and what learners there think", async () => {
  render(<ul>{await settled(await ResourceRow({ resource: course({}) }))}</ul>);
  for (const text of ["کوئرا", "سارا نمونه", /۴.۵ از ۵ در سایت \(۳۳ نظر\)/, /۱۴۰۵/]) expect(screen.getByText(text)).toBeInTheDocument();
});

it("what a page does not say is said to be unknown, never guessed", async () => {
  const bare = course({ level: null, duration_hours: null, duration_minutes: null, price_toman: null });
  render(<ul>{await settled(await ResourceRow({ resource: bare }))}</ul>);
  expect(screen.queryByText(fa.resources.level.beginner)).not.toBeInTheDocument();
  expect(await Price({ resource: bare })).toBe("قیمت نامشخص");
  expect(await Length({ resource: bare })).toBe("نامشخص");
  expect(await Length({ resource: { duration_hours: 1, duration_minutes: 19 } })).toBe("۱۹ دقیقه");
  expect(await Price({ resource: { is_free: true, price_toman: 0, price_usd: null } })).toBe("رایگان");
});

const page = async (query: Record<string, string>) => render(await settled(await ComparePage({ params: Promise.resolve({ locale }), searchParams: Promise.resolve(query) })));

it("courses stand side by side, or only their differences", async () => {
  locale = "en";
  GET.mockResolvedValue({ data: [course({}), course({ id: id(2), title: "SQL", price_toman: 900_000 })] });
  const { unmount } = await page({ ids: [id(1), id(2), "nonsense"].join(",") });
  expect(GET).toHaveBeenCalledWith("/api/v1/resources/compare", { params: { query: { ids: [id(1), id(2)] } } });
  expect(screen.getAllByRole("columnheader")).toHaveLength(2);
  const all = screen.getAllByRole("rowheader").length;
  unmount();
  await page({ ids: [id(1), id(2)].join(","), only: "differences" });
  expect(screen.getAllByRole("rowheader").map((cell) => cell.textContent)).toEqual([en.resources.costLabel]);
  expect(all).toBeGreaterThan(8);
});

it("one course cannot be compared", async () => {
  await page({ ids: id(1) });
  expect(GET).not.toHaveBeenCalled();
  expect(screen.getByText("دو یا سه دوره انتخاب کنید")).toBeInTheDocument();
});

const exercise = (n: number) => ({ id: id(n), source: "quera", title: `تمرین ${n}`, url: `https://quera.org/problemset/${n}`, level: "easy", topics: ["python"], solved: 12, tried: 20, read_at: "2026-12-23T08:00:00Z", skill_ids: [] });

it("a step shows its own exercises and suggests others", async () => {
  GET.mockImplementation(async (path: string) =>
    path === "/api/v1/exercises" ? { data: { exercises: [exercise(1), exercise(2)] } } : { data: [{ exercise: exercise(1), added_at: "2026-12-23T08:00:00Z", done_at: "2026-12-23T09:00:00Z" }] },
  );
  const props = { roadmap: "r", milestone: { id: "m", skill_ids: ["s"] } as never, locale: "fa" };
  const { unmount } = render(await settled(await PracticeOf({ ...props, open: true })));
  expect(screen.getAllByText("تمرین 1")).toHaveLength(1);
  expect(screen.getByRole("button", { name: "افزودن تمرین تمرین 2" })).toBeInTheDocument();
  expect(screen.getAllByRole("link").map((link) => link.getAttribute("href"))).toEqual(["https://quera.org/problemset/1", "https://quera.org/problemset/2"]);
  unmount();
  GET.mockResolvedValue({ data: [] });
  expect(await PracticeOf({ ...props, open: false })).toBeNull();
});

it("official rates say their quarter and where they come from; without them nothing is shown", async () => {
  GET.mockResolvedValue({ data: { quarters: [{ year: 2024, quarter: 4, unemployment: 7.319, participation: 40.201 }], read_at: "2026-12-23T08:00:00Z", source_url: "https://ilostat.ilo.org/" } });
  render(await settled(await LabourMarket({ locale: "fa" })));
  expect(screen.getByText("سه‌ماههٔ ۴ سال ۲۰۲۴ میلادی")).toBeInTheDocument();
  expect(screen.getByText(/۷٫۳/)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "ILOSTAT" })).toHaveAttribute("href", "https://ilostat.ilo.org/");
  GET.mockResolvedValue({ data: { quarters: [], read_at: null, source_url: "https://ilostat.ilo.org/" } });
  expect(await LabourMarket({ locale: "fa" })).toBeNull();
});

it("two roles stand beside each other; a silent Jaryan is said, never counted as none", async () => {
  const gap = { skill_id: id(5), skill_name_fa: "اس‌کیوال", skill_name_en: "SQL", importance: "essential", current_level: 1, required_level: 3, shared: true };
  const path = { role_id: id(1), role_slug: "data-analyst", role_title_fa: "تحلیل‌گر داده", role_title_en: "Data analyst", goal_id: id(9), readiness_percentage: 50, gaps: [gap], hours: 40, weeks: 5, openings: { count: 100, more: true, newest_at: "2026-12-22T08:00:00Z", url: "https://jaryan.test/jobs?q=x", skills: [] } };
  const other = { ...path, role_id: id(2), role_slug: "backend", role_title_fa: "توسعه‌دهندهٔ بک‌اند", goal_id: null, openings: null };
  GET.mockImplementation(async (url: string) => ({
    data: url.endsWith("/compare")
      ? { paths: [path, other] }
      : url.endsWith("/goals")
        ? { goals: [{ role_id: id(1), status: "active", weekly_hours: 8 }] }
        : { roles: [path, other].map((one) => ({ id: one.role_id, title_fa: one.role_title_fa, title_en: one.role_title_en })) },
  }));
  const page = async (query: Record<string, string>) => render(await settled(await PathsPage({ params: Promise.resolve({ locale: "fa" }), searchParams: Promise.resolve(query) })));
  const first = await page({});
  expect(screen.getByText("دو شغل انتخاب کنید")).toBeInTheDocument();
  expect(GET).not.toHaveBeenCalledWith("/api/v1/goals/compare", expect.anything());
  first.unmount();
  await page({ a: id(1), b: id(2), hours: "99" });
  expect(GET).toHaveBeenCalledWith("/api/v1/goals/compare", { params: { query: { role_id: [id(1), id(2)], weekly_hours: 8 } } });
  expect(screen.getByText("بیش از ۱۰۰ آگهی باز")).toBeInTheDocument();
  expect(screen.getByText("جریان جواب نداد")).toBeInTheDocument();
  expect(screen.getByText(/از این‌ها شروع کنید: اس‌کیوال/)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "دیدن هدف" })).toHaveAttribute("href", `/goals/${id(9)}`);
  expect(screen.getByRole("link", { name: "این هدف من است" })).toHaveAttribute("href", "/goals/new?role=backend");
});
