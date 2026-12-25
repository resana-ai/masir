import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { createCalendarFeed, removeCalendarFeed } from "@/lib/mutations";
import { MESSAGES, renderUI } from "@/test/intl";
import { CalendarFeed } from "./calendar-feed";

vi.mock("@/lib/mutations", () => ({ createCalendarFeed: vi.fn(), removeCalendarFeed: vi.fn() }));
vi.mock("@resana/ui/toast", () => ({ toast: vi.fn() }));

const url = "https://masir.example/calendar/example.ics";
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(createCalendarFeed).mockResolvedValue({ ok: true, data: { url } });
  vi.mocked(removeCalendarFeed).mockResolvedValue({ ok: true });
});

it.each(["fa", "en"] as const)("removes the private address and copy control on confirmed revocation in %s", async (locale) => {
  const t = MESSAGES[locale].reminders;
  const user = userEvent.setup();
  renderUI(<CalendarFeed />, locale);
  const make = screen.getByRole("button", { name: t.feedNew });
  const remove = screen.getByRole("button", { name: t.feedRemove });
  make.focus();
  await user.keyboard("{Enter}");
  const creation = await screen.findByRole("alertdialog");
  expect(creation).toHaveTextContent(t.feedBody);
  await user.keyboard("{Escape}");
  expect(createCalendarFeed).not.toHaveBeenCalled();
  await waitFor(() => expect(make).toHaveFocus());
  await user.keyboard("{Enter}");
  const approved = within(await screen.findByRole("alertdialog"));
  approved.getByRole("button", { name: t.feedNew }).focus();
  await user.keyboard("{Enter}");
  const address = await screen.findByRole("textbox", { name: t.feedAddress });
  expect(address).toHaveValue(url);
  expect(address).toHaveAttribute("readonly");
  address.focus();
  expect((address as HTMLInputElement).selectionStart).toBe(0);
  expect((address as HTMLInputElement).selectionEnd).toBe(url.length);
  expect(screen.getByRole("button", { name: t.feedCopy })).toBeEnabled();
  expect(screen.getByRole("status")).not.toHaveTextContent(url);
  await user.click(remove);
  await user.keyboard("{Escape}");
  expect(removeCalendarFeed).not.toHaveBeenCalled();
  expect(screen.getByDisplayValue(url)).toBeVisible();
  await user.click(remove);
  const confirm = within(await screen.findByRole("alertdialog"));
  await user.click(confirm.getByRole("button", { name: t.feedRemove }));
  await waitFor(() => expect(screen.queryByDisplayValue(url)).toBeNull());
  expect(screen.queryByRole("button", { name: t.feedCopy })).toBeNull();
  expect(removeCalendarFeed).toHaveBeenCalledTimes(1);
  expect(screen.getByRole("button", { name: t.feedNew })).toBeEnabled();
});

it("keeps the current address if the API refuses revocation", async () => {
  const t = MESSAGES.en.reminders;
  vi.mocked(removeCalendarFeed).mockResolvedValue({ ok: false, error: { status: 403, title: "Refused" } });
  const user = userEvent.setup();
  renderUI(<CalendarFeed />, "en");
  await user.click(screen.getByRole("button", { name: t.feedNew }));
  await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: t.feedNew }));
  await screen.findByDisplayValue(url);
  await user.click(screen.getByRole("button", { name: t.feedRemove }));
  const dialog = within(screen.getByRole("alertdialog"));
  await user.click(dialog.getByRole("button", { name: t.feedRemove }));
  expect(removeCalendarFeed).toHaveBeenCalledTimes(1);
  await user.keyboard("{Escape}");
  expect(screen.getByDisplayValue(url)).toBeVisible();
  expect(screen.getByRole("button", { name: t.feedCopy })).toBeEnabled();
});

it("keeps the previous address until replacement is confirmed", async () => {
  const t = MESSAGES.en.reminders;
  const second = "https://masir.example/calendar/replacement.ics";
  const user = userEvent.setup();
  renderUI(<CalendarFeed />, "en");
  await user.click(screen.getByRole("button", { name: t.feedNew }));
  await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: t.feedNew }));
  await screen.findByDisplayValue(url);
  vi.mocked(createCalendarFeed).mockResolvedValue({ ok: true, data: { url: second } });
  await user.click(screen.getByRole("button", { name: t.feedNew }));
  expect(createCalendarFeed).toHaveBeenCalledTimes(1);
  const dialog = within(screen.getByRole("alertdialog"));
  await user.click(dialog.getByRole("button", { name: t.feedNew }));
  expect(await screen.findByDisplayValue(second)).toBeVisible();
  expect(screen.queryByDisplayValue(url)).toBeNull();
  expect(createCalendarFeed).toHaveBeenCalledTimes(2);
});

it("stops offering an address if the server may have revoked it but never confirmed", async () => {
  const t = MESSAGES.en.reminders;
  vi.mocked(removeCalendarFeed).mockResolvedValue({ ok: false, error: { status: 504, title: "Timeout" } });
  const user = userEvent.setup();
  renderUI(<CalendarFeed />, "en");
  await user.click(screen.getByRole("button", { name: t.feedNew }));
  await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: t.feedNew }));
  await screen.findByDisplayValue(url);
  await user.click(screen.getByRole("button", { name: t.feedRemove }));
  await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: t.feedRemove }));
  await user.keyboard("{Escape}");
  expect(await screen.findByRole("alert")).toHaveTextContent(t.calendarUnknown);
  expect(screen.queryByDisplayValue(url)).toBeNull();
  expect(screen.queryByRole("button", { name: t.feedCopy })).toBeNull();
  expect(removeCalendarFeed).toHaveBeenCalledTimes(1);
});
