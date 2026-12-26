import { act, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { startTransition, useState } from "react";
import { beforeEach, expect, it, vi } from "vitest";
import type { ActionResult } from "@/lib/action-result";
import fa from "@/i18n/messages/fa.json";
import { renderUI } from "@/test/intl";

// The mocks below run before the rest of this file, so what they hand out is made even earlier.
const { toast, replace, refresh, importSkills, rateSkill, checkCalendar, readLink, addLibraryItem } = vi.hoisted(() => ({
  toast: vi.fn(),
  replace: vi.fn(),
  refresh: vi.fn(),
  importSkills: vi.fn(),
  rateSkill: vi.fn(),
  checkCalendar: vi.fn(),
  readLink: vi.fn(),
  addLibraryItem: vi.fn(),
}));
let params = new URLSearchParams();
vi.mock("@resana/ui/toast", async (original) => ({ ...(await original<object>()), toast }));
vi.mock("next/navigation", () => ({ useSearchParams: () => params }));
vi.mock("@/i18n/navigation", () => ({ Link: "a", usePathname: () => "/resources", useRouter: () => ({ replace, refresh }) }));
vi.mock("@/lib/mutations", () => ({ importSkills, rateSkill, checkCalendar, readLink, addLibraryItem }));

import { CalendarCheck } from "@/app/[locale]/(app)/week/changes/calendar-check";
import { ActionButton, ActionForm, SubmitButton } from "./action-form";
import { FilterBar } from "./filter-bar";
import { AreaField, DateField, SelectField, TextField } from "./form-field";
import { LibraryAdd } from "./library-add";
import { LibraryFields } from "./library-fields";
import { Refresh } from "./live";
import { Pick } from "./pick";
import { ProfileImport } from "./profile-import";

const refused = (fields?: Record<string, string>): ActionResult => ({ ok: false, error: { status: 422, title: "نشد", fields } });

beforeEach(() => {
  vi.clearAllMocks();
  params = new URLSearchParams();
});

it("a form says that it worked, empties itself and uses a new key", async () => {
  const action = vi.fn(async (_: FormData): Promise<ActionResult> => ({ ok: true }));
  const onSuccess = vi.fn();
  renderUI(
    <ActionForm action={action} success="ذخیره شد" onSuccess={onSuccess} reset>
      <TextField name="title" label="عنوان" />
      <SubmitButton>فرستادن</SubmitButton>
    </ActionForm>,
  );
  for (const value of ["یک", "دو"]) {
    // user-event remembers what it typed and does not see that a form was emptied
    await userEvent.clear(screen.getByLabelText("عنوان"));
    await userEvent.type(screen.getByLabelText("عنوان"), value);
    await userEvent.click(screen.getByRole("button", { name: "فرستادن" }));
    await waitFor(() => expect(screen.getByLabelText("عنوان")).toHaveValue(""));
  }
  expect(action.mock.calls.map(([form]) => form.get("title"))).toEqual(["یک", "دو"]);
  expect(new Set(action.mock.calls.map(([form]) => form.get("_idem"))).size).toBe(2);
  expect(toast).toHaveBeenCalledWith({ title: "ذخیره شد", tone: "success" });
  expect(onSuccess).toHaveBeenCalledTimes(2);
});

it("a refused form names the field and keeps its key for the next try", async () => {
  const action = vi.fn(async (_: FormData) => refused({ note: "درست نیست", day: "x", kind: "y" }));
  renderUI(
    <ActionForm action={action}>
      <AreaField name="note" label="یادداشت" />
      <SelectField name="kind" label="نوع" options={[{ value: "a", label: "الف" }]} />
      <DateField name="day" label="روز" defaultValue="2026-12-23" />
      <SubmitButton>فرستادن</SubmitButton>
    </ActionForm>,
  );
  for (let i = 0; i < 2; i++) {
    await userEvent.click(screen.getByRole("button", { name: "فرستادن" }));
    await waitFor(() => expect(action).toHaveBeenCalledTimes(i + 1));
  }
  expect(await screen.findByText("درست نیست")).toBeInTheDocument();
  expect(screen.getByLabelText("یادداشت")).toBeInvalid();
  expect(screen.getByText("نشد")).toBeInTheDocument();
  expect(toast).not.toHaveBeenCalled();
  expect(action.mock.calls[0]![0].get("_idem")).toBe(action.mock.calls[1]![0].get("_idem"));
  expect(action.mock.calls[0]![0].get("day")).toBe("2026-12-23");
});

it("a list shows what was just saved, not what it showed when the page opened", async () => {
  function Progress() {
    const [saved, setSaved] = useState("0");
    return (
      <ActionForm
        action={async (form: FormData): Promise<ActionResult> => {
          startTransition(() => setSaved(String(form.get("progress"))));
          return { ok: true };
        }}
      >
        <SelectField name="progress" label="پیشرفت" defaultValue={saved} options={["0", "50", "100"].map((value) => ({ value, label: value }))} />
        <SubmitButton>ذخیره</SubmitButton>
        <output>{saved}</output>
      </ActionForm>
    );
  }
  renderUI(<Progress />);
  await userEvent.selectOptions(screen.getByLabelText("پیشرفت"), "100");
  await userEvent.click(screen.getByRole("button", { name: "ذخیره" }));
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("100"));
  await waitFor(() => expect(screen.getByLabelText("پیشرفت")).toHaveValue("100"));
});

it("a button runs its action at once and reports a failure", async () => {
  const action = vi.fn(async (_: FormData) => refused());
  renderUI(
    <ActionButton action={action} fields={{ id: "7" }}>
      اجرا
    </ActionButton>,
  );
  await userEvent.click(screen.getByRole("button", { name: "اجرا" }));
  expect(action.mock.calls[0]![0].get("id")).toBe("7");
  await waitFor(() => expect(toast).toHaveBeenCalledWith(expect.objectContaining({ title: "نشد", tone: "danger" })));
});

it("a button with a question does nothing before the answer", async () => {
  const action = vi.fn(async (_: FormData): Promise<ActionResult> => ({ ok: true, message: "پاک شد" }));
  renderUI(
    <ActionButton action={action} confirm={{ title: "حذف؟", description: "برنمی‌گردد", label: "حذف کن", tone: "danger" }}>
      حذف
    </ActionButton>,
  );
  await userEvent.click(screen.getByRole("button", { name: "حذف" }));
  await userEvent.click(await screen.findByRole("button", { name: fa.common.cancel }));
  expect(action).not.toHaveBeenCalled();
  await userEvent.click(screen.getByRole("button", { name: "حذف" }));
  await userEvent.click(await screen.findByRole("button", { name: "حذف کن" }));
  await waitFor(() => expect(toast).toHaveBeenCalledWith({ title: "پاک شد", tone: "success" }));
  await waitFor(() => expect(screen.queryByText("حذف؟")).not.toBeInTheDocument());
});

it("filters live in the address and go back to the first page", async () => {
  params = new URLSearchParams("page=3&level=beginner");
  renderUI(<FilterBar search="جست‌وجو" selects={[{ name: "level", label: "سطح", options: [{ value: "beginner", label: "مقدماتی" }] }]} />);
  await userEvent.selectOptions(screen.getByLabelText("سطح"), "");
  expect(replace).toHaveBeenLastCalledWith("/resources", { scroll: false });
  await userEvent.type(screen.getByRole("searchbox"), "go");
  await waitFor(() => expect(replace).toHaveBeenLastCalledWith("/resources?level=beginner&q=go", { scroll: false }));
});

it("fills in what is known about an own book", () => {
  renderUI(<LibraryFields item={{ title: "شبکه", author: null, url: null, format: "text" } as never} />);
  expect(screen.getByLabelText(new RegExp(fa.saved.itemTitle))).toHaveValue("شبکه");
  expect(screen.getByRole("combobox")).toHaveValue("text");
});

it("asks for fresh data until it is taken off the page", () => {
  vi.useFakeTimers();
  const { unmount } = renderUI(<Refresh seconds={2} />);
  act(() => vi.advanceTimersByTime(4100));
  expect(refresh).toHaveBeenCalledTimes(2);
  unmount();
  vi.advanceTimersByTime(9000);
  expect(refresh).toHaveBeenCalledTimes(2);
  vi.useRealTimers();
});

it("profile skills are suggestions until the person rates them", async () => {
  importSkills.mockResolvedValue({ ok: true, data: { suggestions: [{ skill_id: "s", skill_name_fa: "پایتون", skill_name_en: "Python" }], unmatched: ["Excel"] } });
  renderUI(<ProfileImport statements={["۰", "۱", "۲", "۳", "۴"]} />);
  await userEvent.click(screen.getByRole("button", { name: fa.skills.importNow }));
  expect(await screen.findByText("پایتون")).toBeInTheDocument();
  expect(screen.getByText(/Excel/)).toBeInTheDocument();
  expect(rateSkill).not.toHaveBeenCalled();
});

it("a calendar is stripped before it is sent, and the free weeks are shown", async () => {
  checkCalendar.mockResolvedValue({
    ok: true,
    data: [
      { week_year: 1405, week_number: 41, start_date: "2026-12-26", free_hours: 3, planned_hours: 10 },
      { week_year: 1405, week_number: 42, start_date: "2027-01-02", free_hours: 12, planned_hours: 10 },
    ],
  });
  renderUI(<CalendarCheck goal="g1" />);
  const send = screen.getByRole("button", { name: fa.adapt.check });
  expect(send).toBeDisabled();
  const input = screen.getByLabelText(new RegExp(fa.adapt.choose));
  await userEvent.upload(input, new File(["not a calendar"], "a.ics", { type: "text/calendar" }));
  expect(await screen.findByText(fa.adapt.wrongFile)).toBeInTheDocument();
  const ics = "BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:a\nSUMMARY:پزشک\nDTSTART:20261227T180000\nEND:VEVENT\nEND:VCALENDAR";
  await userEvent.upload(input, new File([ics], "b.ics", { type: "text/calendar" }));
  await waitFor(() => expect(send).toBeEnabled());
  await userEvent.click(send);
  expect(await screen.findByText(fa.adapt.short)).toBeInTheDocument();
  expect(screen.getByText(fa.adapt.enough)).toBeInTheDocument();
  const form = checkCalendar.mock.calls[0]![0] as FormData;
  expect(form.get("ics")).toContain("DTSTART:20261227T180000");
  expect(form.get("ics")).not.toContain("پزشک");
  expect(form.getAll("weekdays")).toEqual(["0", "1", "2", "3", "4", "5"]);
});

it("a pasted address fills the form, and the person saves it", async () => {
  readLink.mockResolvedValue({ ok: true, data: { url: "https://a.ir/c", title: "پایتون", author: "سارا", format: null, minutes: null, already: "r1" } });
  addLibraryItem.mockResolvedValue({ ok: true });
  renderUI(<LibraryAdd />);
  await userEvent.type(screen.getByLabelText(new RegExp(fa.saved.link)), "https://a.ir/c");
  await userEvent.click(screen.getByRole("button", { name: fa.saved.linkButton }));
  await waitFor(() => expect(screen.getByLabelText(new RegExp(fa.saved.itemTitle))).toHaveValue("پایتون"));
  expect(screen.getByRole("link", { name: fa.saved.inCatalogue })).toHaveAttribute("href", "/resources/r1");
  expect(addLibraryItem).not.toHaveBeenCalled();
  await userEvent.click(screen.getByRole("button", { name: fa.saved.addButton }));
  await waitFor(() => expect(addLibraryItem).toHaveBeenCalledOnce());
  const form = addLibraryItem.mock.calls[0]![0] as FormData;
  expect(Object.fromEntries(["title", "author", "url", "format"].map((name) => [name, form.get(name)]))).toEqual({ title: "پایتون", author: "سارا", url: "https://a.ir/c", format: "video" });
});

it("up to three courses are chosen, and the choice is kept in the address", async () => {
  params = new URLSearchParams("q=go&pick=a,b");
  const { unmount } = renderUI(<Pick id="c" title="ج" />);
  await userEvent.click(screen.getByRole("button", { pressed: false }));
  expect(new URL(replace.mock.lastCall![0], "http://x").searchParams.get("pick")).toBe("a,b,c");
  unmount();
  params = new URLSearchParams("pick=a,b,c");
  renderUI(<><Pick id="a" title="الف" /><Pick id="d" title="د" /></>);
  expect(screen.getByRole("button", { pressed: false })).toBeDisabled();
  await userEvent.click(screen.getByRole("button", { pressed: true }));
  expect(new URL(replace.mock.lastCall![0], "http://x").searchParams.get("pick")).toBe("b,c");
});
