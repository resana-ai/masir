import { screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { MESSAGES, renderUI, translator } from "@/test/intl";

const GET = vi.fn();
let locale: "fa" | "en" = "en";
vi.mock("next-intl/server", () => ({ setRequestLocale: vi.fn(), getTranslations: async (name: string) => translator(name, locale) }));
vi.mock("@/i18n/navigation", () => ({ Link: "a", useRouter: () => ({ refresh: vi.fn() }) }));
vi.mock("@/lib/api/client", () => ({ api: async () => ({ GET }) }));
vi.mock("@/lib/api/server", () => ({ unwrap: (answer: { data: unknown }) => answer.data }));
vi.mock("@/lib/mutations", () => ({ joinCohort: vi.fn(), setSharing: vi.fn(), leaveCohort: vi.fn() }));
vi.mock("./product-figure", () => ({ ProductFigure: () => null }));

import CohortsPage from "@/app/[locale]/(app)/cohorts/page";

const id = "33ff320f-e3dc-4385-81ae-e61acb6ad9e3";
const program = { cohort_id: id, status: "active", program_name: "Spring", organization_name: "Atlas", share_level: "aggregate_only", joined_at: "2026-11-01T00:00:00Z" };
const details = { user_id: "participant-88", joined_at: program.joined_at, consented_at: null, role_id: "role-1", readiness_percentage: 42.5, milestones_completed: 6, active_this_week: true };

beforeEach(() => GET.mockReset());

it.each(["fa", "en"] as const)("reveals the exact disclosure for one joined cohort only (%s)", async (language) => {
  locale = language;
  GET.mockResolvedValueOnce({ data: [program, { ...program, cohort_id: "other", program_name: "Winter" }] }).mockResolvedValueOnce({ data: details });
  renderUI(await CohortsPage({ params: Promise.resolve({ locale }), searchParams: Promise.resolve({ preview: id }) }), locale);
  expect(GET).toHaveBeenCalledWith("/api/v1/me/cohorts/{cohort_id}/sharing-preview", { params: { path: { cohort_id: id } } });
  expect(screen.getByText("participant-88")).toBeVisible();
  expect(screen.getByText("role-1")).toBeVisible();
  expect(screen.getAllByRole("button", { name: MESSAGES[locale].cohorts.share })).toHaveLength(1);
  expect(document.querySelector('input[name="share"]')).toBeNull();
});

it("ignores an unjoined cohort id and keeps withdrawal directly accessible", async () => {
  locale = "en";
  GET.mockResolvedValueOnce({ data: [{ ...program, share_level: "individual" }] });
  renderUI(await CohortsPage({ params: Promise.resolve({ locale }), searchParams: Promise.resolve({ preview: "someone-else" }) }), locale);
  expect(GET).toHaveBeenCalledTimes(1);
  expect(screen.getByRole("button", { name: MESSAGES.en.cohorts.stop })).toBeVisible();
  expect(screen.queryByText("participant-88")).toBeNull();
});
