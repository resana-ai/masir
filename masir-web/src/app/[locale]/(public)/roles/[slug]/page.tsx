import { Alert } from "@resana/ui/alert";
import { Badge } from "@resana/ui/badge";
import { Button } from "@resana/ui/button";
import { PageHeader } from "@resana/ui/page-header";
import { Table, TBody, TD, TH, THead, TR } from "@resana/ui/table";
import { ArrowLeft, ArrowUpRight, ChartColumn, Puzzle } from "lucide-react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTranslations } from "next-intl/server";
import { cache, Suspense } from "react";
import { AppLink } from "@/components/app-link";
import { LevelMark } from "@/components/level-field";
import { LabourMarket } from "@/components/labour-market";
import { Facts, Section } from "@/components/parts";
import { api } from "@/lib/api/client";
import { optional, unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { inLocale } from "@/lib/names";
import { MARKET_DAYS, MARKET_FLOOR } from "@/lib/options";
import { pageLocale } from "@/lib/page";
import { getMe } from "@/lib/session";

type Props = { params: Promise<{ locale: string; slug: string }> };

const getRole = cache(async (slug: string) => {
  if (!/^[a-z0-9-]{1,100}$/.test(slug)) notFound();
  return unwrap(await (await api()).GET("/api/v1/roles/{slug}", { params: { path: { slug } } }));
});

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, slug } = await params;
  return { title: inLocale(locale).title(await getRole(slug)) };
}

export default async function RolePage({ params }: Props) {
  const locale = await pageLocale(params);
  const { slug } = await params;
  const t = await getTranslations("role");
  const names = await getTranslations("roles");
  const f = formatter(locale);
  const say = inLocale(locale);
  const role = await getRole(slug);
  const client = await api();
  const [market, openings, me] = await Promise.all([
    client.GET("/api/v1/roles/{role_id}/market", { params: { path: { role_id: role.id } } }).then(unwrap),
    client.GET("/api/v1/roles/{role_id}/openings", { params: { path: { role_id: role.id } } }).then(optional),
    getMe(),
  ]);
  const goals = me ? unwrap(await client.GET("/api/v1/goals")).goals : [];
  const mine = goals.find((goal) => goal.role_id === role.id && (goal.status === "active" || goal.status === "paused"));
  const needs = role.skill_requirements ?? [];
  const summary = market.market_summary;
  return (
    <>
      <PageHeader
        title={say.title(role)}
        description={say.description(role)}
        breadcrumbs={[{ label: names("title"), href: "/roles" }, { label: say.title(role) }]}
        renderLink={(crumb, children) => <AppLink href={crumb.href}>{children}</AppLink>}
        meta={
          <>
            <Badge>{names(`level.${role.level}`)}</Badge>
            <Badge tone="outline">{names.has(`category.${role.category}` as never) ? names(`category.${role.category}` as never) : names("category.other")}</Badge>
          </>
        }
        actions={
          <Button asChild>
            <AppLink href={mine ? `/goals/${mine.id}` : `/goals/new?role=${role.slug}`}>
              {mine ? t("openGoal") : t("setGoal")}
              <ArrowLeft aria-hidden className="ltr:rotate-180" />
            </AppLink>
          </Button>
        }
      />
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
        <Section icon={Puzzle} title={t("needs")} description={t("needsBody")}>
          <div className="-mx-5 -mb-5 overflow-hidden rounded-b-card border-t border-line sm:-mx-6 sm:-mb-6 [&>*]:rounded-none [&>*]:border-0">
            <Table aria-label={t("needs")}>
              <THead>
                <TR>
                  <TH>{t("skill")}</TH>
                  <TH>{t("level")}</TH>
                  <TH>{t("demand")}</TH>
                  <TH>
                    <span className="sr-only">{t("learn")}</span>
                  </TH>
                </TR>
              </THead>
              <TBody>
                {needs.map((need) => (
                  <TR key={need.skill_id}>
                    <TD mobileLabel={t("skill")}>
                      <span className="font-medium">{say.skill(need)}</span>
                      <span className="block text-xs text-muted">{t(need.importance)}</span>
                    </TD>
                    <TD mobileLabel={t("level")}>
                      <LevelMark level={need.min_level ?? 1} />
                    </TD>
                    <TD mobileLabel={t("demand")} className={need.market_demand == null ? "text-muted" : "font-medium tabular-nums"}>
                      {need.market_demand == null ? t("notMeasured") : f.percent(need.market_demand)}
                    </TD>
                    <TD mobileLabel={null} className="text-end">
                      <AppLink href={`/resources?skill_id=${need.skill_id}`} className="text-sm underline underline-offset-4">
                        {t("learn")}
                      </AppLink>
                    </TD>
                  </TR>
                ))}
              </TBody>
            </Table>
          </div>
        </Section>
        <Section icon={ChartColumn} title={t("market")} description={t("marketBody", { days: f.number(MARKET_DAYS) })}>
          {market.insufficient_data ? (
            <Alert tone="info" title={t("tooFew")}>
              {t("tooFewBody", { n: f.number(market.sample_size), floor: f.number(MARKET_FLOOR) })}
            </Alert>
          ) : (
            <Facts
              items={[
                [t("posts"), f.number(summary.total_postings)],
                [t("remote"), f.percent((summary.remote_percentage ?? 0) / 100)],
                [t("cities"), summary.cities?.length ? f.list(summary.cities) : "—"],
                [t("window"), t("fromTo", { from: f.date(summary.window.start_date), to: f.date(summary.window.end_date) })],
              ]}
            />
          )}
          {openings?.count ? (
            <a href={openings.url} className="inline-flex items-center gap-2 justify-self-start text-sm font-medium underline underline-offset-4">
              {t("jaryan", { n: f.number(openings.count) })}
              <ArrowUpRight aria-hidden className="size-4 rtl:-scale-x-100" />
            </a>
          ) : null}
          <p className="text-xs text-muted">{t("computed", { time: f.dateTime(market.computed_at) })}</p>
          <AppLink href="/methodology" className="justify-self-start text-sm underline underline-offset-4">
            {t("how")}
          </AppLink>
        </Section>
        <Suspense fallback={null}>
          <LabourMarket locale={locale} />
        </Suspense>
      </div>
    </>
  );
}
