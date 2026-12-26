import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { MESSAGES, renderUI } from "@/test/intl";
import { GroupCodes, NewStudyGroup, RenewCode } from "./group-code";

const { createStudyGroup, renewGroupCode } = vi.hoisted(() => ({
  createStudyGroup: vi.fn(),
  renewGroupCode: vi.fn(),
}));

vi.mock("@/lib/mutations", () => ({ createStudyGroup, renewGroupCode }));

beforeEach(() => {
  createStudyGroup.mockReset().mockResolvedValue({ ok: true, data: { id: "one", code: "ABC123" } });
  renewGroupCode.mockReset().mockResolvedValue({ ok: true, data: { id: "one", code: "DEF456" } });
});

async function issued(locale: "en" | "fa", target = "one") {
  renderUI(<GroupCodes organizers={["one", "two"]}>
    <NewStudyGroup />
    <RenewCode group={target} />
  </GroupCodes>, locale);
  const user = userEvent.setup();
  const t = MESSAGES[locale].study;
  await user.type(screen.getByRole("textbox", { name: t.name }), "Practice");
  await user.click(screen.getByRole("button", { name: t.make }));
  expect(await screen.findByText("ABC123")).toBeVisible();
  const trigger = screen.getByRole("button", { name: t.newCode });
  await user.click(trigger);
  const dialog = await screen.findByRole("alertdialog");
  expect(dialog).toHaveTextContent(t.renewBody);
  expect(renewGroupCode).not.toHaveBeenCalled();
  const confirm = within(dialog).getByRole("button", { name: t.newCode });
  return { user, trigger, confirm };
}

it.each(["en", "fa"] as const)("does not leave the expired code on screen after replacement (%s)", async (locale) => {
  const { user, confirm } = await issued(locale);
  await user.click(confirm);
  expect(await screen.findByText("DEF456")).toBeVisible();
  expect(renewGroupCode).toHaveBeenCalledOnce();
  expect(renewGroupCode.mock.calls[0]![0].get("group_id")).toBe("one");
  expect(screen.queryByText("ABC123")).toBeNull();
});

it.each(["en", "fa"] as const)("lets the organizer cancel before replacing the working code (%s)", async (locale) => {
  const { user, trigger } = await issued(locale);
  expect(screen.getByRole("alertdialog")).toBeVisible();
  await user.keyboard("{Escape}");
  await waitFor(() => expect(trigger).toHaveFocus());
  expect(renewGroupCode).not.toHaveBeenCalled();
  expect(screen.getByText("ABC123")).toBeVisible();
});

it("retains the working code when the server refuses the change", async () => {
  renewGroupCode.mockResolvedValueOnce({ ok: false, error: { title: "Unchanged", status: 409 } });
  const { user, confirm } = await issued("en");
  await user.click(confirm);
  await waitFor(() => expect(confirm).toBeEnabled());
  expect(renewGroupCode).toHaveBeenCalledOnce();
  expect(screen.getByText("ABC123")).toBeVisible();
  expect(screen.queryByText("DEF456")).toBeNull();
});

it("keeps another group's new invitation intact", async () => {
  renewGroupCode.mockResolvedValueOnce({ ok: true, data: { id: "two", code: "LMN456" } });
  const { user, confirm } = await issued("en", "two");
  await user.click(confirm);
  expect(await screen.findByText("LMN456")).toBeVisible();
  expect(screen.getByText("ABC123")).toBeVisible();
});
