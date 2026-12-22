import { Badge } from "@resana/ui/badge";
import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { SectionTitle } from "@resana/ui/section-title";
import { CalendarDays, Check, Undo2, X } from "lucide-react";
import { redirect } from "next/navigation";
import { getTranslations } from "next-intl/server";
import { ActionButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { param } from "@/components/pager";
import { Section } from "@/components/parts";
import { getPathname } from "@/i18n/navigation";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { decideChange } from "@/lib/mutations";
import { pageLocale, type PageProps, titled } from "@/lib/page";
import type { PlanChange } from "@/lib/types";
import { weekStart } from "@/lib/week";
import { CalendarCheck } from "./calendar-check";

export const generateMetadata = titled("adapt");

export default async function PlanChangesPage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const t = await getTranslations("adapt");
  const week = await getTranslations("week");
  const f = formatter(locale);
  const client = await api();
  const { goals } = unwrap(await client.GET("/api/v1/goals"));
  const asked = param(await searchParams, "goal");
  const active = goals.filter((one) => one.status === "active");
  const goal = active.find((one) => one.id === asked) ?? active[0];
  if (!goal) redirect(getPathname({ href: "/week", locale }));
  const changes = unwrap(await client.GET("/api/v1/goals/{goal_id}/plan-changes", { params: { path: { goal_id: goal.id } } }));
  const open = changes.filter((change) => change.status === "proposed");
  const settled = changes.filter((change) => change.status !== "proposed");

  const words = (change: PlanChange) => {
    if (change.kind === "missed") {
      const { weeks = [] } = change.details as { weeks?: unknown[] };
      return {
        title: t("missed", { weeks: f.number(change.after) }),
        body: t("missedBody", { count: f.number(weeks.length), hours: f.number(change.before) }),
      };
    }
    const { days = [], free_hours = 0 } = change.details as { days?: { name: string; date: string }[]; free_hours?: number };
    const names = [...new Set(days.map((day) => (t.has(`days.${day.name}` as never) ? t(`days.${day.name}` as never) : f.date(day.date))))];
    const date = f.day(`${weekStart({ year: change.week_year, week: change.week_number })}T12:00:00Z`);
    return {
      title: `${t("week", { week: f.number(change.week_number), date })}: ${t("hours", { before: f.number(change.before), after: f.number(change.after) })}`,
      body: change.kind === "holiday" ? t("holiday", { days: names.join(locale === "fa" ? "، " : ", ") }) : t("calendar", { hours: f.number(free_hours) }),
    };
  };
  const row = (change: PlanChange) => {
    const { title, body } = words(change);
    return (
      <li key={change.id} className="flex flex-wrap items-center justify-between gap-4 p-5 sm:px-6">
        <div className="min-w-0 flex-1 basis-64">
          <h3 className="font-medium">{title}</h3>
          <p className="mt-1 text-sm text-muted">{body}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {change.status === "proposed" ? (
            <>
              <ActionButton action={decideChange} fields={{ change_id: change.id, accept: "true" }} size="sm" success={t("done")} aria-label={t("acceptFor", { what: title })}>
                <Check aria-hidden /> {t("accept")}
              </ActionButton>
              <ActionButton action={decideChange} fields={{ change_id: change.id, accept: "false" }} size="sm" variant="outline" success={t("kept")}>
                <X aria-hidden /> {t("decline")}
              </ActionButton>
            </>
          ) : (
            <>
              <Badge tone="outline">{t(change.status)}</Badge>
              <ActionButton
                action={decideChange}
                fields={{ change_id: change.id, accept: String(change.status === "declined") }}
                size="sm"
                variant="ghost"
                success={t("done")}
              >
                <Undo2 aria-hidden /> {change.status === "declined" ? t("accept") : t("undo")}
              </ActionButton>
            </>
          )}
        </div>
      </li>
    );
  };
  return (
    <>
      <PageHeader
        title={t("title")}
        description={t("description")}
        breadcrumbs={[{ label: week("title"), href: `/week?goal=${goal.id}` }, { label: t("open") }]}
        renderLink={(crumb, children) => <AppLink href={crumb.href}>{children}</AppLink>}
      />
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <div className="grid gap-5">
          <Card>
            <SectionTitle className="border-b border-line px-5 py-4 font-semibold sm:px-6">{t("open")}</SectionTitle>
            {open.length ? (
              <ul className="divide-y divide-line">{open.map(row)}</ul>
            ) : (
              <EmptyState art="calendar" product={BRAND_ID} locale={f.locale} title={t("none")} description={t("noneBody")} />
            )}
            <p className="border-t border-line px-5 py-3 text-xs leading-6 text-muted sm:px-6">{t("lunar")}</p>
          </Card>
          {settled.length ? (
            <Card>
              <SectionTitle className="border-b border-line px-5 py-4 font-semibold sm:px-6">{t("settled")}</SectionTitle>
              <ul className="divide-y divide-line">{settled.map(row)}</ul>
            </Card>
          ) : null}
        </div>
        <Section icon={CalendarDays} title={t("file")} description={t("fileBody")}>
          <CalendarCheck goal={goal.id} />
        </Section>
      </div>
    </>
  );
}
