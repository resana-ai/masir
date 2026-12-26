import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AppShell } from "@resana/ui/app-shell";
import { UIProvider } from "@resana/ui/provider";
import { expect, it } from "vitest";

it.each(["fa", "en"] as const)("keeps the active workspace available in the %s mobile menu", async (locale) => {
  const user = userEvent.setup();
  const assistant = locale === "en" ? "AI assistant" : "دستیار هوشمند";
  render(
    <UIProvider locale={locale}>
      <AppShell
        nav={[]}
        navLabel="Menu"
        pathname="/"
        brand={<span id="header-mark">Product</span>}
        drawerBrand={<span id="drawer-mark">Product · Workshop</span>}
        copilot={{ href: "https://resana.test/copilot?org=org_workshop", label: assistant }}
      >
        <main>Content</main>
      </AppShell>
    </UIProvider>,
  );
  expect(screen.getByRole("banner")).toHaveAttribute("data-assistant");
  const menu = screen.getByRole("button", { name: locale === "en" ? "Open menu" : "باز کردن منو" });
  await user.click(menu);
  const drawer = within(await screen.findByRole("dialog"));
  expect(drawer.getByText("Product · Workshop")).toBeVisible();
  expect(drawer.getByRole("link", { name: assistant })).toHaveAttribute(
    "href",
    "https://resana.test/copilot?org=org_workshop",
  );
  expect(document.querySelectorAll("#header-mark")).toHaveLength(1);
  await user.keyboard("{Escape}");
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(menu).toHaveFocus();
});
