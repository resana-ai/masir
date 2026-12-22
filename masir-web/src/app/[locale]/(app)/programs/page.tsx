import { Alert } from "@resana/ui/alert";
import { Button } from "@resana/ui/button";
import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { Building2 } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { AppLink } from "@/components/app-link";
import { Section } from "@/components/parts";
import { ProductFigure } from "@/components/product-figure";
import { Status } from "@/components/status";
import { api } from "@/lib/api/client";
import { call } from "@/lib/api/raw";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { env } from "@/lib/env";
import { formatter } from "@/lib/format";
import { inLocale } from "@/lib/names";
import { pageLocale, type PageProps, titled } from "@/lib/page";
import { getMe } from "@/lib/session";
import type { Cohort } from "@/lib/types";
import { NewProgram } from "./new-program";

export const generateMetadata = titled("programs");

export default async function ProgramsPage({ params }: PageProps) {
  const locale = await pageLocale(params);
  const t = await getTranslations("programs");
  const f = formatter(locale);
  const say = inLocale(locale);
  const me = await getMe();
  const org = me?.orgs.find((one) => one.id === me.org_id);
  const head = (
    <div className="workspace-intro section-intro">
      <PageHeader title={t("title")} description={org ? t("description", { org: org.name }) : t("intro")} />
      <ProductFigure panel scene="cohorts" />
    </div>
  );
  if (!me?.is_org_admin || !org) {
    return (
      <>
        {head}
        <Alert
          tone="info"
          title={t("adminsOnly")}
          action={
            me?.orgs.length ? (
              <Button asChild size="sm" variant="outline">
                <AppLink href="/account"><Building2 aria-hidden /> {t("chooseOrg")}</AppLink>
              </Button>
            ) : undefined
          }
        >
          {me?.orgs.length ? t("adminsOnlyBody") : t("noOrg")}
        </Alert>
      </>
    );
  }
  const [cohorts, { roles }] = await Promise.all([
    call<Cohort[]>("GET", "/api/v1/org/cohorts", { org: org.id }).then(unwrap),
    (await api()).GET("/api/v1/roles", { params: { query: { limit: 100 } } }).then(unwrap),
  ]);
  return (
    <>
      {head}
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <Card className="max-lg:order-2">
          {cohorts.length ? (
            <ul className="divide-y divide-line">
              {cohorts.map((cohort) => (
                <li key={cohort.id} className="relative grid gap-1 p-5 hover:bg-surface-2/60 sm:px-6">
                  <div className="flex flex-wrap items-center gap-2">
                    <AppLink href={`/programs/${cohort.id}`} className="me-auto font-medium after:absolute after:inset-0">
                      <bdi>{cohort.name}</bdi>
                    </AppLink>
                    <Status value={cohort.status} />
                  </div>
                  <p className="text-sm text-muted">
                    {t("line", { members: f.number(cohort.member_count), capacity: f.number(cohort.capacity), date: f.date(cohort.expires_at) })}
                  </p>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState art="people" product={BRAND_ID} locale={f.locale} title={t("empty")} description={t("emptyBody")} />
          )}
        </Card>
        <Section title={t("new")}>
          <NewProgram
            roles={[{ value: "", label: t("anyRole") }, ...roles.map((role) => ({ value: role.id, label: say.title(role) }))]}
            capacity={f.digits(100)}
            days={f.digits(90)}
            origin={env().APP_URL}
          />
        </Section>
      </div>
    </>
  );
}
