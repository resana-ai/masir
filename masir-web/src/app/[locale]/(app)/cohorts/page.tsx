import { Badge } from "@resana/ui/badge";
import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { Eye, KeyRound, LogIn, LogOut, Users } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { ActionButton, ActionForm, SubmitButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { TextField } from "@/components/form-field";
import { param } from "@/components/pager";
import { Facts, Section } from "@/components/parts";
import { FragmentSection } from "@/components/fragment-section";
import { ProductFigure } from "@/components/product-figure";
import { Status } from "@/components/status";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { joinCohort, leaveCohort, setSharing } from "@/lib/mutations";
import { PRIVACY_FLOOR } from "@/lib/options";
import { pageLocale, type PageProps, titled } from "@/lib/page";

export const generateMetadata = titled("cohorts");

export default async function CohortsPage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const query = await searchParams;
  const code = param(query, "code")?.slice(0, 40);
  const t = await getTranslations("cohorts");
  const f = formatter(locale);
  const client = await api();
  const cohorts = unwrap(await client.GET("/api/v1/me/cohorts"));
  const selected = cohorts.find((cohort) => cohort.cohort_id === param(query, "preview"));
  const preview = selected
    ? unwrap(await client.GET("/api/v1/me/cohorts/{cohort_id}/sharing-preview", {
        params: { path: { cohort_id: selected.cohort_id } },
      }))
    : undefined;
  return (
    <>
      <div className="workspace-intro section-intro">
        <PageHeader title={t("title")} description={t("description")} />
        <ProductFigure panel scene="cohorts" />
      </div>
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <FragmentSection id="my-cohorts" label={t("title")} className="grid min-w-0 scroll-mt-24 gap-4 max-lg:order-2">
          {cohorts.length ? (
            cohorts.map((cohort) => {
              const shares = cohort.share_level === "individual";
              const shown = cohort.cohort_id === selected?.cohort_id ? preview : undefined;
              return (
                <Section icon={Users}
                  key={cohort.cohort_id}
                  title={<bdi>{cohort.program_name}</bdi>}
                  description={cohort.organization_name ?? undefined}
                  actions={<Status value={cohort.status} />}
                >
                  <Facts
                    items={[
                      [t("role"), cohort.target_role ?? t("anyRole")],
                      [t("joined"), f.date(cohort.joined_at)],
                    ]}
                  />
                  {shown && (
                    <section className="grid min-w-0 gap-3 rounded-xl border border-line p-4" id="sharing-preview" aria-labelledby="preview-heading">
                      <h3 id="preview-heading" className="font-semibold">
                        {t("visibleTo", { org: cohort.organization_name ?? t("theOrg") })}
                      </h3>
                      <p className="text-sm text-muted">{t("previewNote")}</p>
                      <Facts items={[
                        [t("accountId"), <bdi key="person" dir="ltr">{shown.user_id}</bdi>],
                        [t("joined"), f.dateTime(shown.joined_at)],
                        [t("roleId"), shown.role_id ? <bdi key="role" dir="ltr">{shown.role_id}</bdi> : t("unavailable")],
                        [t("readiness"), shown.readiness_percentage == null ? t("unavailable") : f.percent(shown.readiness_percentage / 100, 1)],
                        [t("stepsDone"), f.number(shown.milestones_completed)],
                        [t("activeWeek"), shown.active_this_week ? t("yes") : t("no")],
                        [t("grantedAt"), shown.consented_at ? f.dateTime(shown.consented_at) : t("onConsent")],
                      ]} />
                      <AppLink href="/cohorts" className="w-fit text-sm underline underline-offset-4">{t("closePreview")}</AppLink>
                    </section>
                  )}
                  <div className="flex flex-wrap items-center gap-3 border-t border-line pt-4 text-sm">
                    <Badge tone={shares ? "warning" : "neutral"}>{shares ? t("sharing") : t("notSharing")}</Badge>
                    {!shown && (
                      <AppLink href={`/cohorts?preview=${cohort.cohort_id}#sharing-preview`} prefetch={false}
                        className="inline-flex min-h-10 items-center gap-2 font-medium underline underline-offset-4">
                        <Eye aria-hidden size={16} /> {t("preview")}
                      </AppLink>
                    )}
                    {(shares || shown) && <ActionButton
                      action={setSharing}
                      fields={{ cohort_id: cohort.cohort_id, share_level: shares ? "aggregate_only" : "individual" }}
                      variant="outline"
                      size="sm"
                      success={shares ? t("stopped") : t("shared")}
                      confirm={
                        shares
                          ? undefined
                          : { title: t("share"), description: t("shareBody", { org: cohort.organization_name ?? t("theOrg") }), label: t("share") }
                      }
                    >
                      <Eye aria-hidden /> {shares ? t("stop") : t("share")}
                    </ActionButton>}
                    <ActionButton
                      action={leaveCohort}
                      fields={{ cohort_id: cohort.cohort_id }}
                      variant="danger-ghost"
                      size="sm"
                      className="ms-auto"
                      success={t("left")}
                      confirm={{ title: t("leave"), description: t("leaveBody"), label: t("leave"), tone: "danger" }}
                    >
                      <LogOut aria-hidden /> {t("leave")}
                    </ActionButton>
                  </div>
                </Section>
              );
            })
          ) : (
            <Card>
              <EmptyState art="people" product={BRAND_ID} locale={f.locale} title={t("empty")} description={t("emptyBody")} />
            </Card>
          )}
        </FragmentSection>
        <FragmentSection id="join-cohort" label={t("join")} className="min-w-0 scroll-mt-24">
          <Section icon={KeyRound} title={t("join")} description={t("joinBody", { floor: f.number(PRIVACY_FLOOR) })}>
            <ActionForm action={joinCohort} className="grid gap-4">
              <TextField
                name="code"
                label={t("code")}
                dir="ltr"
                required
                minLength={4}
                maxLength={40}
                autoComplete="off"
                placeholder="XXXX-XXXX-XXXX"
                defaultValue={code}
              />
              <p className="text-sm text-muted">{t("joinPrivate")}</p>
              <SubmitButton className="justify-self-start"><LogIn aria-hidden /> {t("join")}</SubmitButton>
            </ActionForm>
          </Section>
        </FragmentSection>
      </div>
    </>
  );
}
