import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MESSAGES, renderUI } from "@/test/intl";
import { CardMaker } from "./card-maker";
import { LibraryAdd } from "./library-add";

const actions = vi.hoisted(() => ({ addCard: vi.fn(), draftCards: vi.fn(), addLibraryItem: vi.fn(), readLink: vi.fn() }));
vi.mock("@/lib/mutations", () => actions);
vi.mock("@/i18n/navigation", () => ({ Link: "a" }));

const press = (name: string) => fireEvent.click(screen.getByRole("button", { name }));
const edit = (field: Element, value: string) => fireEvent.change(field, { target: { value } });
const saved = (action: ReturnType<typeof vi.fn>, index: number) =>
  Object.fromEntries((action.mock.calls[index]![0] as FormData).entries());

function holdFirstSave(action: ReturnType<typeof vi.fn>, data?: unknown) {
  let release!: () => void;
  const wait = new Promise<void>((resolve) => { release = resolve; });
  action.mockResolvedValue({ ok: true, data }).mockImplementationOnce(async () => {
    await wait;
    return { ok: true, data };
  });
  return () => act(async () => { release(); });
}

beforeEach(() => { vi.resetAllMocks(); });

describe.each(["en", "fa"] as const)("edits during a save in %s", (locale) => {
  const { saved: library, cards } = MESSAGES[locale];

  it("ignores details for a link replaced before the lookup finishes", async () => {
    const course = { title: "Layout", url: "https://courses.test/layout" };
    const release = holdFirstSave(actions.readLink, course);
    renderUI(<LibraryAdd />, locale);
    const url = screen.getByPlaceholderText("https://");
    edit(url, course.url);
    press(library.linkButton);
    await waitFor(() => expect(actions.readLink).toHaveBeenCalledOnce());
    edit(url, "https://courses.test/type");
    await release();
    expect(url).toHaveValue("https://courses.test/type");
    expect(screen.queryByDisplayValue(course.title)).toBeNull();
    expect(actions.addLibraryItem).not.toHaveBeenCalled();
  });

  it("requires a choice before replacing details typed while a lookup was pending", async () => {
    const course = { title: "Layout", author: "Tutor", url: "https://courses.test/layout", format: "video" };
    const release = holdFirstSave(actions.readLink, course);
    const { container } = renderUI(<LibraryAdd />, locale);
    const url = screen.getByPlaceholderText("https://");
    edit(url, course.url);
    press(library.linkButton);
    await waitFor(() => expect(actions.readLink).toHaveBeenCalledOnce());
    edit(container.querySelector('[name="title"]')!, "My own notes");
    await release();
    expect(screen.getByDisplayValue("My own notes")).toBeVisible();
    press(library.keepDetails);
    expect(screen.getByDisplayValue("My own notes")).toBeVisible();
    expect(screen.queryByText(course.title)).toBeNull();
    edit(url, course.url);
    press(library.linkButton);
    await screen.findByText(course.title);
    press(library.useDetails);
    expect(screen.getByDisplayValue(course.title)).toBeVisible();
    expect(screen.getByDisplayValue(course.author)).toBeVisible();
    expect(screen.queryByDisplayValue("My own notes")).toBeNull();
    expect(actions.addLibraryItem).not.toHaveBeenCalled();
  });

  it("preserves the next book entered while an imported course is saving", async () => {
    const course = { title: "Layout", author: "Tutor", url: "https://courses.test/layout", format: "video" };
    const book = { title: "Typography", author: "Editor", url: "", format: "book" };
    actions.readLink.mockResolvedValue({ ok: true, data: { ...course, already: null, minutes: null } });
    const release = holdFirstSave(actions.addLibraryItem);
    renderUI(<LibraryAdd />, locale);
    edit(screen.getByPlaceholderText("https://"), course.url);
    press(library.linkButton);
    const form = (await screen.findByDisplayValue(course.title)).closest("form")!;
    press(library.addButton);
    await waitFor(() => expect(actions.addLibraryItem).toHaveBeenCalledOnce());
    const first = saved(actions.addLibraryItem, 0);
    expect(first).toMatchObject(course);
    for (const [name, value] of Object.entries(book)) edit(form.elements.namedItem(name) as Element, value);
    await release();
    expect(screen.getByDisplayValue(book.title)).toBeVisible();
    expect(actions.addLibraryItem).toHaveBeenCalledOnce();
    press(library.addButton);
    await waitFor(() => expect(actions.addLibraryItem).toHaveBeenCalledTimes(2));
    const second = saved(actions.addLibraryItem, 1);
    expect(second).toMatchObject(book);
    expect(second._idem).not.toEqual(first._idem);
    await waitFor(() => expect(screen.queryByDisplayValue(book.title)).toBeNull());
    expect(screen.queryByDisplayValue(course.title)).toBeNull();
  });

  it("keeps a second question on the same note until explicitly saved", async () => {
    const draft = { question: "Which object is mutable?", answer: "A list", quote: "Lists are mutable. Tuples are immutable." };
    const next = { question: "Which object is immutable?", answer: "A tuple" };
    actions.draftCards.mockResolvedValue({ ok: true, data: [draft] });
    const release = holdFirstSave(actions.addCard);
    renderUI(<CardMaker item="item_1" drafts />, locale);
    press(cards.draft);
    const question = await screen.findByDisplayValue(draft.question);
    press(cards.keep);
    await waitFor(() => expect(actions.addCard).toHaveBeenCalledOnce());
    const first = saved(actions.addCard, 0);
    expect(first).toMatchObject({ ...draft, item_id: "item_1", made_by: "ai" });
    edit(question, next.question);
    edit(screen.getByDisplayValue(draft.answer), next.answer);
    await release();
    expect(screen.getByDisplayValue(next.answer)).toBeVisible();
    expect(actions.addCard).toHaveBeenCalledOnce();
    press(cards.keep);
    await waitFor(() => expect(actions.addCard).toHaveBeenCalledTimes(2));
    const second = saved(actions.addCard, 1);
    expect(second).toMatchObject({ ...next, item_id: "item_1", made_by: "ai", quote: draft.quote });
    expect(second._idem).not.toEqual(first._idem);
    await waitFor(() => expect(screen.queryByText(draft.quote)).toBeNull());
    expect(actions.draftCards).toHaveBeenCalledOnce();
  });
});
