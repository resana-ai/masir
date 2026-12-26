import { render } from "@testing-library/react";
import { UIProvider } from "@resana/ui/provider";
import { createTranslator, NextIntlClientProvider } from "next-intl";
import { cloneElement, Fragment, isValidElement, type ReactElement, type ReactNode } from "react";
import en from "@/i18n/messages/en.json";
import fa from "@/i18n/messages/fa.json";

export const MESSAGES = { fa, en } as const;

/** A next-intl translator like the one `getTranslations(namespace)` returns on the server. */
export function translator(namespace?: string, locale: "fa" | "en" = "fa") {
  return createTranslator({ locale, messages: MESSAGES[locale], namespace: namespace as never });
}

const isAsync = (type: unknown): type is (props: object) => Promise<ReactNode> =>
  typeof type === "function" && type.constructor.name === "AsyncFunction";

/** The server does this in the app: it waits for async parts inside a part. The DOM of a test cannot. */
export async function settled(node: ReactNode): Promise<ReactNode> {
  if (Array.isArray(node)) {
    const items = await Promise.all(node.map(settled));
    return items.map((item, index) => (isValidElement(item) && item.key === null ? <Fragment key={index}>{item}</Fragment> : item));
  }
  if (!isValidElement<Record<string, unknown>>(node)) return node;
  if (isAsync(node.type)) return settled(await node.type(node.props));
  const props: Record<string, unknown> = {};
  for (const [name, value] of Object.entries(node.props)) {
    if (isValidElement(value) || Array.isArray(value)) props[name] = name === "children" || isValidElement(value) ? await settled(value as ReactNode) : value;
  }
  return cloneElement(node, props);
}

/** Render a client component with the app's providers (messages, locale, design-system context). */
export function renderUI(ui: ReactElement, locale: "fa" | "en" = "fa") {
  return render(
    <NextIntlClientProvider locale={locale} messages={MESSAGES[locale]} timeZone="Asia/Tehran">
      <UIProvider locale={locale}>{ui}</UIProvider>
    </NextIntlClientProvider>,
  );
}
