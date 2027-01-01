import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { createTranslator, NextIntlClientProvider } from "next-intl";
import { beforeEach, expect, it, vi } from "vitest";
import fa from "@/i18n/messages/fa.json";
import type { Card, Project } from "@/lib/types";
import { MESSAGES, settled, translator } from "@/test/intl";

const { addCard, answerCard, draftCards, saveProject, shareMonth, stopSharingMonth } = vi.hoisted(() => ({ addCard: vi.fn(), answerCard: vi.fn(), draftCards: vi.fn(), saveProject: vi.fn(), shareMonth: vi.fn(), stopSharingMonth: vi.fn() }));
vi.mock("@/lib/mutations", () => ({ addCard, answerCard, draftCards, saveProject, shareMonth, stopSharingMonth }));
vi.mock("next-intl/server", () => ({ getTranslations: async (name: string) => translator(name, "fa") }));
vi.mock("@/i18n/navigation", () => ({ Link: "a", usePathname: () => "/", useRouter: () => ({ replace: vi.fn() }), getPathname: ({ href }: { href: string }) => href }));

import { CardDeck } from "./card-deck";
import { CardMaker } from "./card-maker";
import { MonthParts } from "./month-parts";
import { MonthShare } from "./month-share";
import { ProjectWork } from "./project-work";

const show = (node: React.ReactNode) =>
  render(
    <NextIntlClientProvider locale="fa" messages={fa} timeZone="Asia/Tehran">
      {node}
    </NextIntlClientProvider>,
  );
const press = (name: string) => fireEvent.click(screen.getByRole("button", { name }));
const last = (action: ReturnType<typeof vi.fn>) => Object.fromEntries((action.mock.lastCall![0] as FormData).entries());
const card: Card = { id: "c1", item_id: "i1", question: "yield چه می‌کند؟", answer: "یک مقدار در هر بار", quote: "yield یک مقدار می‌دهد", made_by: "ai", box: 1, due_on: "2026-12-23", reviewed_at: null };

beforeEach(() => {
  vi.clearAllMocks();
  draftCards.mockReset();
  for (const action of [addCard, answerCard, saveProject, stopSharingMonth]) action.mockResolvedValue({ ok: true });
});

it.each(["1", "3"])("shows the English due count for %s and links back to the source without grading", (n) => {
  const t = createTranslator({ locale: "en", messages: MESSAGES.en, namespace: "cards" });
  render(
    <NextIntlClientProvider locale="en" messages={MESSAGES.en} timeZone="Asia/Tehran">
      <CardDeck card={card} left={t("left", { n })} />
    </NextIntlClientProvider>,
  );
  expect(screen.getByText(`${n} left to review today`)).toBeInTheDocument();
  press("Show the answer");
  expect(screen.getByRole("link", { name: "Open the original notes" })).toHaveAttribute("href", "/saved/i1");
  expect(answerCard).not.toHaveBeenCalled();
});

it("a card hides its answer until asked and then takes what the person says", async () => {
  show(<CardDeck card={card} left="۲ کارت" />);
  expect(screen.queryByText(card.answer)).toBeNull();
  expect(screen.getByText(fa.cards.ai)).toBeInTheDocument();
  press(fa.cards.show);
  expect(screen.getByText(card.answer)).toBeInTheDocument();
  expect(screen.getByText(card.quote!)).toBeInTheDocument();
  press(fa.cards.again);
  await waitFor(() => expect(answerCard).toHaveBeenCalled());
  expect(last(answerCard)).toMatchObject({ card_id: "c1", known: "false" });
});

it("AI drafts are marked, quote the note, and are stored only when kept", async () => {
  let answer: (value: unknown) => void = () => undefined;
  draftCards.mockReturnValue(new Promise((resolve) => (answer = resolve)));
  show(<CardMaker item="i1" drafts />);
  press(fa.cards.draft);
  expect(await screen.findByText(fa.common.working)).toBeVisible(); // a model may take more than a minute
  answer({ ok: true, data: [{ question: "سؤال", answer: "پاسخ", quote: "خط یادداشت" }] });
  expect(await screen.findByText("خط یادداشت")).toBeInTheDocument();
  expect(screen.queryByText(fa.common.working)).toBeNull();
  expect(addCard).not.toHaveBeenCalled();
  press(fa.cards.keep);
  await waitFor(() => expect(addCard).toHaveBeenCalled());
  expect(last(addCard)).toMatchObject({ item_id: "i1", made_by: "ai", quote: "خط یادداشت", question: "سؤال", answer: "پاسخ" });
  await waitFor(() => expect(screen.queryByText("خط یادداشت")).toBeNull());
});

it("when AI is disabled only manual editing remains and no change to notes is requested", async () => {
  show(<CardMaker item="i1" drafts={null} />);
  expect(screen.queryByRole("button", { name: fa.cards.draft })).toBeNull();
  expect(screen.queryByText(fa.cards.draftNeedsNotes)).toBeNull();
  fireEvent.change(screen.getByRole("textbox", { name: /سؤال/ }), { target: { value: "پرسش من" } });
  fireEvent.change(screen.getByRole("textbox", { name: /پاسخ/ }), { target: { value: "پاسخ من" } });
  press(fa.cards.add);
  await waitFor(() => expect(addCard).toHaveBeenCalledOnce());
  expect(last(addCard)).toMatchObject({ item_id: "i1", question: "پرسش من", answer: "پاسخ من" });
  expect(draftCards).not.toHaveBeenCalled();
});

it("without notes AI is not offered, and an empty answer is said", async () => {
  const none = show(<CardMaker item="i1" drafts={false} />);
  expect(screen.queryByRole("button", { name: fa.cards.draft })).toBeNull();
  none.unmount();
  draftCards.mockResolvedValue({ ok: true, data: [] });
  show(<CardMaker item="i1" drafts />);
  press(fa.cards.draft);
  expect(await screen.findByText(fa.cards.draftNone)).toBeInTheDocument();
});

it.each([
  [503, fa.cards.draftUnavailable],
  [429, fa.cards.draftLimit],
  [409, fa.cards.draftNeedsNotes],
  [0, fa.cards.draftUnavailable],
] as const)("an unavailable draft (%s) preserves manual typing and offers a direct way back", async (status, message) => {
  if (status) draftCards.mockResolvedValueOnce({ ok: false, error: { status, title: "Private provider detail" } });
  else draftCards.mockRejectedValueOnce(new Error("Private transport detail"));
  draftCards.mockResolvedValueOnce({ ok: true, data: [{ question: "اول", answer: "پاسخ", quote: "متن" }] });
  show(<CardMaker item="i1" drafts />);
  const manual = screen.getByRole("textbox", { name: /سؤال/ });
  fireEvent.change(manual, { target: { value: "پرسش من" } });
  press(fa.cards.draft);
  expect(await screen.findByRole("alert")).toHaveTextContent(message);
  expect(screen.getByRole("button", { name: fa.cards.draft })).toHaveAttribute("aria-disabled", "false");
  expect(screen.queryByText(/Private/)).toBeNull();
  press(fa.cards.writeMyOwn);
  expect(manual).toHaveFocus();
  expect(manual).toHaveValue("پرسش من");
  expect(draftCards).toHaveBeenCalledTimes(1);
  press(fa.cards.draft);
  expect(await screen.findByDisplayValue("اول")).toBeVisible();
  expect(screen.queryByRole("alert")).toBeNull();
  expect(manual).toHaveValue("پرسش من");
  expect(manual).toHaveFocus();
  expect(addCard).not.toHaveBeenCalled();
});

it("focus goes to the next distinct draft, preserving edits, then returns to the trigger", async () => {
  draftCards.mockResolvedValueOnce({ ok: true, data: ["اول", "دوم"].map((question) => ({ question, answer: "مثال", quote: "یادداشت من" })) });
  show(<CardMaker item="i1" drafts />);
  const trigger = screen.getByRole("button", { name: fa.cards.draft });
  trigger.focus();
  fireEvent.click(trigger);
  await waitFor(() => expect(screen.getByDisplayValue("اول")).toHaveFocus());
  fireEvent.click(trigger);
  expect(draftCards).toHaveBeenCalledTimes(1);
  fireEvent.change(screen.getByDisplayValue("دوم"), { target: { value: "ویرایش" } });
  const [first, second] = screen.getAllByRole("button", { name: fa.cards.dismissDraft });
  first!.focus();
  fireEvent.click(first!);
  expect(screen.getByDisplayValue("ویرایش")).toHaveFocus();
  second!.focus();
  fireEvent.click(second!);
  expect(trigger).toHaveFocus();
  expect(addCard).not.toHaveBeenCalled();
});

it("a late answer cannot follow the person to a different library item", async () => {
  let resolve: (result: unknown) => void = () => undefined;
  draftCards.mockReturnValueOnce(new Promise((done) => { resolve = done; }));
  const view = show(<CardMaker item="first" drafts />);
  press(fa.cards.draft);
  expect(await screen.findByText(fa.common.working)).toBeVisible();
  view.rerender(<NextIntlClientProvider locale="fa" messages={fa} timeZone="Asia/Tehran"><CardMaker item="second" drafts /></NextIntlClientProvider>);
  await act(async () => {
    resolve({ ok: true, data: [{ question: "پیشین", answer: "پاسخ", quote: "یادداشت قبلی" }] });
  });
  expect(screen.queryByDisplayValue("پیشین")).toBeNull();
  expect(screen.queryByText("یادداشت قبلی")).toBeNull();
  expect(addCard).not.toHaveBeenCalled();
});

const project = {
  id: "p1",
  title: "فروشگاه",
  brief: "یک API کوچک",
  detailed_requirements: "با آزمون",
  estimated_hours: 12,
  status: "in_progress",
  self_check: { works: 2 },
  result_url: "https://git.example/shop",
  deliverables: [
    { id: "a", item: "مدل داده", completed: true },
    { id: "b", item: "آزمون", completed: false },
  ],
} as unknown as Project;

it("an open project keeps steps, check and link; a closed one only shows them", async () => {
  const open = show(await settled(await ProjectWork({ project, open: true, locale: "fa" })));
  expect(screen.getByRole("checkbox", { name: /مدل داده/ })).toBeChecked();
  expect(screen.getByLabelText(new RegExp(fa.project.criterion.works))).toHaveValue("2");
  press(fa.common.save);
  await waitFor(() => expect(saveProject).toHaveBeenCalled());
  expect(last(saveProject)).toMatchObject({ project_id: "p1", check_works: "2", check_shown: "0", result_url: "https://git.example/shop" });
  open.unmount();
  show(await settled(await ProjectWork({ project, open: false, locale: "fa" })));
  expect(screen.queryByRole("button", { name: fa.common.save })).toBeNull();
  expect(screen.getByRole("link", { name: new RegExp(fa.project.seeResult) })).toHaveAttribute("href", "https://git.example/shop");
});

it("a month shows only the parts it was given", async () => {
  show(await settled(await MonthParts({ milestones: [{ title: "SQL", completed_on: "2026-12-23", project_url: null }], finished: null, readiness: [{ role_title_fa: "تحلیل‌گر", role_title_en: "Analyst", first: 25, last: 50 }], locale: "fa" })));
  expect(screen.getByText("SQL")).toBeInTheDocument();
  expect(screen.getByText(/از .*۲۵.* به .*۵۰/)).toBeInTheDocument();
  expect(screen.queryByText(fa.month.finished)).toBeNull();
});

it("keeps exactly the chosen parts when retrying a refused monthly share", async () => {
  shareMonth.mockResolvedValueOnce({
    ok: false, error: { status: 422, title: "Check report", fields: { note: "Invalid" } },
  }).mockResolvedValueOnce({ ok: true, data: { token: "retry" } });
  show(<MonthShare year={1405} month={10} shared="در ۲ دی" name="سارا" />);
  const readiness = screen.getByRole("checkbox", { name: fa.month.readiness });
  const tasks = screen.getByRole("checkbox", { name: fa.month.tasks });
  fireEvent.click(readiness);
  fireEvent.click(tasks);
  press(fa.month.shareAgain);
  expect(await screen.findByText("Check report")).toBeVisible();
  expect(readiness).not.toBeChecked();
  expect(tasks).toBeChecked();
  press(fa.month.shareAgain);
  expect(await screen.findByText(/\/shared\/retry$/)).toBeVisible();
  expect(shareMonth).toHaveBeenCalledTimes(2);
  for (const [form] of shareMonth.mock.calls) {
    expect((form as FormData).getAll("parts")).toEqual(["milestones", "finished", "tasks"]);
  }
});

it("the link of a shared month is shown once and can be ended", async () => {
  shareMonth.mockResolvedValue({ ok: true, data: { token: "secret" } });
  show(<MonthShare year={1405} month={10} shared="در ۲ دی" name="سارا" />);
  press(fa.month.shareAgain);
  expect(await screen.findByText(/\/shared\/secret$/)).toBeInTheDocument();
  expect((shareMonth.mock.lastCall![0] as FormData).getAll("parts")).toEqual(["milestones", "finished", "readiness"]);
  press(fa.month.stop);
  fireEvent.click((await screen.findAllByRole("button", { name: fa.month.stop })).at(-1)!);
  await waitFor(() => expect(stopSharingMonth).toHaveBeenCalled());
  expect(last(stopSharingMonth)).toMatchObject({ year: "1405", month: "10" });
});

it("saving one suggestion leaves edits to other questions on the same line intact", async () => {
  const quote = "لیست تغییرپذیر است، تاپل نه.";
  draftCards.mockResolvedValueOnce({ ok: true, data: [
    { question: "کدام تغییرپذیر است؟", answer: "لیست", quote },
    { question: "کدام تغییرپذیر نیست؟", answer: "تاپل", quote },
  ] });
  show(<CardMaker item="i1" drafts />);
  press(fa.cards.draft);
  const second = await screen.findByDisplayValue("تاپل");
  fireEvent.change(second, { target: { value: "یک تاپل" } });
  fireEvent.click(screen.getAllByRole("button", { name: fa.cards.keep })[0]!);
  await waitFor(() => expect(screen.queryByDisplayValue("لیست")).toBeNull());
  expect(screen.getByDisplayValue("یک تاپل")).toBeVisible();
  expect(last(addCard)).toMatchObject({ question: "کدام تغییرپذیر است؟", answer: "لیست", quote });
  press(fa.cards.keep);
  await waitFor(() => expect(addCard).toHaveBeenCalledTimes(2));
  expect(last(addCard)).toMatchObject({ question: "کدام تغییرپذیر نیست؟", answer: "یک تاپل", quote });
  expect(screen.queryByText(fa.cards.draftNone)).toBeNull();
});

it("a draft may be dismissed without writing a card or showing a false empty result", async () => {
  draftCards.mockResolvedValueOnce({ ok: true, data: [{ question: "این چیست؟", answer: "تاپل", quote: "نمونه" }] });
  show(<CardMaker item="i1" drafts />);
  press(fa.cards.draft);
  await screen.findByDisplayValue("تاپل");
  press(fa.cards.dismissDraft);
  expect(addCard).not.toHaveBeenCalled();
  expect(screen.queryByDisplayValue("تاپل")).toBeNull();
  expect(screen.queryByText(fa.cards.draftNone)).toBeNull();
});
