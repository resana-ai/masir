import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { Activity } from "react";
import { expect, it, vi } from "vitest";
import { ActionForm } from "./action-form";

const page = (mode: "visible" | "hidden", action: () => Promise<never>) => (
  <Activity mode={mode}>
    <ActionForm action={action}>
      <input name="title" aria-label="title" />
      <button type="submit">save</button>
    </ActionForm>
  </Activity>
);

// First in this file: React waits for every action under way, and the ones below never end.
it("keeps what was typed when the API refuses it, and empties the form after a success", async () => {
  const action = vi
    .fn()
    .mockResolvedValueOnce({ ok: false, error: { title: "This address is taken", fields: { title: "taken" } } })
    .mockResolvedValueOnce({ ok: true, data: undefined });
  render(page("visible", action));
  fireEvent.change(screen.getByLabelText("title"), { target: { value: "sara" } });
  await act(async () => fireEvent.click(screen.getByText("save")));
  expect(await screen.findByText("This address is taken")).toBeInTheDocument();
  expect(screen.getByLabelText("title")).toHaveValue("sara");
  await act(async () => fireEvent.click(screen.getByText("save")));
  await waitFor(() => expect(screen.getByLabelText("title")).toHaveValue(""));
});

it("starts again after a save that led to another page, as Next keeps the page that was left", async () => {
  // a server action that redirects never gives its answer to the form
  const action = vi.fn(() => new Promise<never>(() => {}));
  const { rerender } = render(page("visible", action));
  fireEvent.change(screen.getByLabelText("title"), { target: { value: "طراح" } });
  await act(async () => fireEvent.click(screen.getByText("save")));
  expect(action).toHaveBeenCalledOnce();
  rerender(page("hidden", action));
  rerender(page("visible", action));
  expect(screen.getByLabelText("title")).toHaveValue("");
});

it("keeps what was typed but not sent", () => {
  const action = () => new Promise<never>(() => {});
  const { rerender } = render(page("visible", action));
  fireEvent.change(screen.getByLabelText("title"), { target: { value: "طراح" } });
  rerender(page("hidden", action));
  rerender(page("visible", action));
  expect(screen.getByLabelText("title")).toHaveValue("طراح");
});
