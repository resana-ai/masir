import { Alert } from "@resana/ui/alert";
import { Button } from "@resana/ui/button";
import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { Progress } from "@resana/ui/progress";
import { Plus, Scale } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { AppLink } from "@/components/app-link";
import { CopilotReview } from "@/components/copilot-review";
import { ProductFigure } from "@/components/product-figure";
import { Status } from "@/components/status";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { copilotContext } from "@/lib/copilot";
import { formatter } from "@/lib/format";
import { inLocale } from "@/lib/names";
import { pageLocale, type PageProps, titled } from "@/lib/page";
import { getMe } from "@/lib/session";

export const generateMetadata = titled("goals");

export default async function GoalsPage({ params }: PageProps) {
  const locale = await pageLocale(params);
  const t = await getTranslations("goals");
  const f = formatter(locale);
  const say = inLocale(locale);
  const me = await getMe();
  const { goals, active_count, quota_limit, can_create_more } = unwrap(await (await api()).GET("/api/v1/goals"));
  const order = ["active", "paused", "achieved", "abandoned"];
  const sorted = goals.toSorted((a, b) => order.indexOf(a.status) - order.indexOf(b.status) || b.created_at.localeCompare(a.created_at));
  const add = (
    <Button asChild>
      <AppLink href="/roles">
        <Plus aria-hidden /> {t("add")}
      </AppLink>
    </Button>
  );
  return (
    <>
      <div className="workspace-intro section-intro">
        <PageHeader
          title={t("title")}
          description={t("description")}
          meta={
            <span className="text-sm text-muted">
              {quota_limit === null ? t("unlimited", { n: f.number(active_count) }) : t("quota", { n: f.number(active_count), limit: f.number(quota_limit) })}
            </span>
          }
          actions={
            <>
              {goals.length && can_create_more ? add : null}
              <Button asChild variant="outline">
                <AppLink href="/compare"><Scale aria-hidden /> {t("compare")}</AppLink>
              </Button>
            </>
          }
        />
        <ProductFigure panel scene="goals" />
      </div>
      {goals.length && !can_create_more ? (
        <Alert tone="info" title={t("full")} className="mb-5">
          {t("fullBody")}
        </Alert>
      ) : null}
      <Card>
        {sorted.length ? (
          <ul className="divide-y divide-line">
            {sorted.map((goal) => (
              <li key={goal.id} className="relative grid items-center gap-x-6 gap-y-3 p-4 hover:bg-surface-2/60 sm:grid-cols-[minmax(0,1fr)_minmax(12rem,20rem)_auto] sm:px-6">
                <div className="min-w-0">
                  <AppLink href={`/goals/${goal.id}`} className="font-medium after:absolute after:inset-0">
                    {say.role(goal)}
                  </AppLink>
                  <p className="text-sm text-muted">{t("line", { hours: f.number(goal.weekly_hours), date: f.date(goal.start_date) })}</p>
                </div>
                <Progress
                  size="sm"
                  value={(goal.current_readiness ?? 0) * 100}
                  label={t("readiness")}
                  valueText={t("ofTarget", { now: f.percent(goal.current_readiness ?? 0), target: f.percent(goal.target_readiness) })}
                />
                <Status value={goal.status} />
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState art="chart" product={BRAND_ID} locale={f.locale} title={t("empty")} description={t("emptyBody")} actions={add} />
        )}
      </Card>
      <CopilotReview context={copilotContext(me?.org_id, me?.orgs)} locale={locale} />
    </>
  );
}
