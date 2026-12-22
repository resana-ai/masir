import { PageHeader } from "@resana/ui/page-header";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTranslations } from "next-intl/server";
import { MonthParts } from "@/components/month-parts";
import { Section } from "@/components/parts";
import { api } from "@/lib/api/client";
import { optional } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { monthName } from "@/lib/month";
import { pageLocale } from "@/lib/page";

type Props = { params: Promise<{ locale: string; token: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "month" });
  return { title: t("sharedTitle"), robots: { index: false, follow: false }, referrer: "no-referrer" };
}

/** A month somebody chose to show. Without a valid link there is nothing here. */
export default async function SharedMonthPage({ params }: Props) {
  const locale = await pageLocale(params);
  const { token } = await params;
  if (!/^[\w-]{43}$/.test(token)) notFound();
  const page = optional(await (await api()).GET("/api/v1/shared-months/{token}", { params: { path: { token } } }));
  if (!page) notFound();
  const t = await getTranslations("month");
  const f = formatter(locale);
  const month = monthName(page, locale);
  return (
    <>
      <PageHeader title={page.name ? t("of", { name: page.name, month }) : month} description={t("sharedBody", { date: f.date(page.shared_at) })} />
      <div className="mx-auto grid w-full max-w-3xl gap-5">
        {page.note ? (
          <Section title={t("note")}>
            <p className="whitespace-pre-line text-sm leading-7" dir="auto">
              {page.note}
            </p>
          </Section>
        ) : null}
        {page.tasks ? (
          <Section title={t("tasks")}>
            <p>{t("doneOf", { n: f.number(page.tasks[0] ?? 0), all: f.number(page.tasks[1] ?? 0) })}</p>
          </Section>
        ) : null}
        <MonthParts milestones={page.milestones} finished={page.finished} readiness={page.readiness} locale={locale} />
      </div>
    </>
  );
}
