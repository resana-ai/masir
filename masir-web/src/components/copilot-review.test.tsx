import { render, screen } from "@testing-library/react";
import { renderToStaticMarkup } from "react-dom/server";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import { copilotContext, copilotUrl } from "@/lib/copilot";
import { CopilotReview } from "./copilot-review";

afterEach(() => vi.unstubAllEnvs());

it("leaves independent installations and unknown organizations alone", () => {
  for (const config of [
    "",
    "javascript:bad",
    "http://",
    "https://user@core.invalid/copilot",
    "https://c.invalid/copilot?run=1",
  ]) {
    vi.stubEnv("RESANA_COPILOT_URL", config);
    expect(copilotUrl()).toBeNull();
  }
  vi.stubEnv("RESANA_COPILOT_URL", "https://core.invalid/copilot");
  expect(copilotContext("org_other", ["org_active"])).toBeNull();
  expect(copilotContext("org_a&run=1", ["org_a&run=1"])).toBeNull();
  expect(copilotContext(null, [])).toBeNull();
  const { container } = render(<CopilotReview context={null} locale="fa" />);
  expect(container).toBeEmptyDOMElement();
});

it.each(["fa", "en"])("previews ordered, read-only workflows before opening Core (%s)", async (locale) => {
  vi.stubEnv("RESANA_COPILOT_URL", "https://core.invalid/copilot/");
  const context = copilotContext("org_active", ["org_other", { id: "org_active" }]);
  const markup = renderToStaticMarkup(<CopilotReview context={context} locale={locale} />);
  expect(markup).toMatch(/<select[^>]+disabled/u);
  const user = userEvent.setup();
  render(<CopilotReview context={context} locale={locale} />);
  const link = screen.getByRole("link");
  const read = () => new URL(link.getAttribute("href")!);
  expect(read().href).toBe(
    "https://core.invalid/copilot?org=org_active&lang=" + locale + "&playbook=masir_next",
  );
  expect(link).toHaveAttribute("rel", "noopener noreferrer");
  const chooser = screen.getByRole("combobox");
  const preview = document.getElementById(chooser.getAttribute("aria-describedby")!);
  expect(chooser).toBeEnabled();
  expect(chooser).toHaveAccessibleName(locale === "fa" ? "انتخاب کار" : "Choose a workflow");
  expect(link).toHaveAccessibleDescription(
    locale === "fa" ? "در زبانهٔ تازه باز می‌شود." : "Opens in a new tab.",
  );
  expect(preview).toHaveAttribute("aria-live", "polite");
  const checkTitle = () => {
    const selected = (chooser as HTMLSelectElement).selectedOptions[0]!;
    expect(chooser.parentElement?.querySelector(".review-selection")).toHaveTextContent(selected.label);
    expect([...read().searchParams.keys()].sort()).toEqual(["lang", "org", "playbook"]);
    expect(read().searchParams.get("org")).toBe("org_active");
    expect(read().searchParams.get("lang")).toBe(locale);
    expect(read().searchParams.get("playbook")).toBe(selected.value);
  };
  checkTitle();
  expect(screen.getAllByRole("listitem")).toHaveLength(1);
  await user.selectOptions(chooser, "career_plan");
  checkTitle();
  expect(read().searchParams.get("playbook")).toBe("career_plan");
  expect(screen.getAllByRole("listitem")).toHaveLength(2);
  await user.selectOptions(chooser, "masir_library");
  checkTitle();
  expect(read().searchParams.get("playbook")).toBe("masir_library");
  expect(screen.getAllByRole("listitem")).toHaveLength(1);
  expect(preview).toHaveTextContent(locale === "fa" ? "کل کتابخانهٔ شخصی" : "whole personal library");
  expect(preview).toHaveTextContent(locale === "fa" ? "فقط با تأیید شما" : "Starts only when you confirm");
  expect(preview).not.toHaveTextContent(locale === "fa" ? "عنوان شغلی" : "Enter the role");
  expect(screen.queryByRole("button")).toBeNull();
});
