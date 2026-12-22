import { Button } from "@resana/ui/button";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { CalendarDays, ChevronLeft, ChevronRight, Share2 } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { AppLink } from "@/components/app-link";
import { MonthParts } from "@/components/month-parts";
import { MonthShare } from "@/components/month-share";
import { param } from "@/components/pager";
import { Facts, Section } from "@/components/parts";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { begun, monthKey, monthName, moved, readMonth } from "@/lib/month";
import { pageLocale, type PageProps, titled } from "@/lib/page";
import { getMe } from "@/lib/session";

export const generateMetadata = titled("month");

/** One Jalali month, counted from what the person recorded, and what they want to show of it. */
export default async function MonthPage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const t = await getTranslations("month");
  const f = formatter(locale);
  const at = readMonth(param(await searchParams, "m"));
  const [{ facts, shared_at }, me] = await Promise.all([(await api()).GET("/api/v1/me/months/{year}/{month}", { params: { path: at } }).then(unwrap), getMe()]);
  const following = moved(at, 1);
  const empty = !facts.tasks_done && !facts.milestones.length && !facts.finished.length;
  return (
    <>
      <PageHeader
        title={monthName(at, locale)}
        description={t("description")}
        actions={
          <>
            <Button asChild variant="outline" size="icon">
              <AppLink href={`/month?m=${monthKey(moved(at, -1))}`} aria-label={t("before")}>
                <ChevronLeft aria-hidden className="rtl:rotate-180" />
              </AppLink>
            </Button>
            {begun(following) ? (
              <Button asChild variant="outline" size="icon">
                <AppLink href={`/month?m=${monthKey(following)}`} aria-label={t("after")}>
                  <ChevronRight aria-hidden className="rtl:rotate-180" />
                </AppLink>
              </Button>
            ) : null}
          </>
        }
      />
      {empty ? (
        <EmptyState
          art="calendar"
          product={BRAND_ID}
          locale={f.locale}
          title={t("empty")}
          description={facts.tasks_planned ? t("emptyPlanned", { n: f.number(facts.tasks_planned) }) : t("emptyBody")}
          actions={
            <Button asChild variant="outline">
              <AppLink href="/week"><CalendarDays aria-hidden /> {t("week")}</AppLink>
            </Button>
          }
        />
      ) : (
        <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
          <div className="grid gap-5">
            <Section title={t("tasks")}>
              <Facts
                items={[
                  [t("done"), t("doneOf", { n: f.number(facts.tasks_done), all: f.number(facts.tasks_planned) })],
                  [facts.hours_are_planned ? t("hoursPlanned") : t("hours"), t("hoursValue", { n: f.number(facts.hours_done) })],
                ]}
              />
            </Section>
            <MonthParts milestones={facts.milestones} finished={facts.finished} readiness={facts.readiness} locale={locale} />
          </div>
          <Section icon={Share2} title={t("shareTitle")} description={t("shareBody")}>
            <MonthShare key={monthKey(at)} year={at.year} month={at.month} name={me?.name ?? ""} shared={shared_at ? t("sharedAt", { date: f.date(shared_at) }) : null} />
          </Section>
        </div>
      )}
    </>
  );
}
