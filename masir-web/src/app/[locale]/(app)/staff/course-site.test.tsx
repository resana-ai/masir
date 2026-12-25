import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { formatter } from "@/lib/format";
import { switchSource } from "@/lib/mutations";
import { MESSAGES, renderUI } from "@/test/intl";
import { CourseSite } from "./course-site";

vi.mock("@/lib/mutations", () => ({ switchSource: vi.fn() }));
vi.mock("@resana/ui/toast", () => ({ toast: vi.fn() }));

const prior = {
  key: "sample",
  name_en: "Sample college",
  name_fa: "دانشکده نمونه",
  website: "https://college.example.test",
  last_success: "2026-12-12T08:45:00Z",
  next_at: "2026-12-14T08:45:00Z",
  allowed: true,
  enabled: false,
  status: "ok",
  courses: 8,
  exercises: 2,
} as const;

beforeEach(() => vi.clearAllMocks());

it.each(["fa", "en"] as const)("marks a paused site as off after a successful read in %s", async (locale) => {
  const user = userEvent.setup();
  const { staff, status } = MESSAGES[locale];
  const f = formatter(locale);
  renderUI(<CourseSite source={prior} />, locale);
  expect(screen.getByText(status.off)).toBeVisible();
  expect(screen.queryByText(status.ok)).toBeNull();
  expect(screen.getByText(staff.sourceRead.replace("{time}", f.dateTime(prior.last_success)))).toBeVisible();
  expect(screen.queryByText(staff.sourceNext.replace("{time}", f.dateTime(prior.next_at)))).toBeNull();
  const turnOn = screen.getByRole("button", { name: staff.on });
  expect(turnOn).toHaveAccessibleDescription(locale === "fa" ? prior.name_fa : prior.name_en);
  turnOn.focus();
  await user.keyboard("{Enter}");
  expect(await screen.findByRole("alertdialog")).toHaveTextContent(staff.switchOnBody);
  await user.keyboard("{Escape}");
  await waitFor(() => expect(turnOn).toHaveFocus());
  expect(switchSource).not.toHaveBeenCalled();
});

it.each(["fa", "en"] as const)("keeps a closed site distinct and never offers activation in %s", (locale) => {
  renderUI(<CourseSite source={{ ...prior, allowed: false, status: "closed" }} />, locale);
  expect(screen.getByText(MESSAGES[locale].status.closed)).toBeVisible();
  expect(screen.getByText(MESSAGES[locale].staff.sourceClosed)).toBeVisible();
  expect(screen.queryByRole("button")).toBeNull();
});

it("still shows the next run on an active site", () => {
  renderUI(<CourseSite source={{ ...prior, enabled: true }} />, "en");
  expect(screen.getByText(MESSAGES.en.status.ok)).toBeVisible();
  expect(screen.getByText(MESSAGES.en.staff.sourceNext.replace("{time}", formatter("en").dateTime(prior.next_at)))).toBeVisible();
  expect(screen.getByRole("button", { name: MESSAGES.en.staff.off })).toBeVisible();
});
