import { Alert } from "@resana/ui/alert";
import { PageHeader } from "@resana/ui/page-header";
import { SectionTitle } from "@resana/ui/section-title";
import { Table, TBody, TD, TH, THead, TR } from "@resana/ui/table";
import { ChartColumn, Check, Globe, Play, RefreshCw, Scale } from "lucide-react";
import { notFound } from "next/navigation";
import { getTranslations } from "next-intl/server";
import { ActionButton, ActionForm, SubmitButton } from "@/components/action-form";
import { AreaField, SelectField, TextField } from "@/components/form-field";
import { choice } from "@/components/pager";
import { Disclosure, Section } from "@/components/parts";
import { Status } from "@/components/status";
import { ViewTabs } from "@/components/view-tabs";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { recomputeDemand, resolveReport, runAudit } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import { pageLocale, type PageProps, titled } from "@/lib/page";
import { getMe } from "@/lib/session";
import { CourseSite } from "./course-site";

export const generateMetadata = titled("staff");

const VIEWS = ["pending", "resolved"] as const;

export default async function StaffPage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  if (!(await getMe())?.is_staff) notFound();
  const view = choice(await searchParams, "view", VIEWS) ?? "pending";
  const t = await getTranslations("staff");
  const f = formatter(locale);
  const say = inLocale(locale);
  const client = await api();
  const [reports, audits, { roles }, sources] = await Promise.all([
    client.GET("/api/v1/ops/reports/broken-links", { params: { query: { status_filter: view } } }).then(unwrap),
    client.GET("/api/v1/ops/audits/counterfactual").then(unwrap),
    client.GET("/api/v1/roles", { params: { query: { limit: 100 } } }).then(unwrap),
    client.GET("/api/v1/ops/sources").then(unwrap),
  ]);
  return (
    <>
      <PageHeader title={t("title")} description={t("description")} />
      <div className="grid gap-5">
        <section>
          <SectionTitle className="mb-3 font-semibold">{t("reports")}</SectionTitle>
          <ViewTabs label={t("reports")} current={view} items={VIEWS.map((value) => ({ value, label: t(value), href: `/staff?view=${value}` }))} />
          <div className="grid gap-3">
            {reports.length ? (
              reports.map((report) => (
                <Disclosure
                  key={report.id}
                  title={
                    <span className="flex min-w-0 flex-1 flex-wrap items-center gap-3">
                      <bdi className="me-auto">{report.resource_title}</bdi>
                      <Status value={report.resource_status} />
                      <span className="text-xs text-muted">{f.date(report.reported_at)}</span>
                    </span>
                  }
                >
                  {/^https?:\/\//.test(report.resource_url) ? (
                    <a href={report.resource_url} target="_blank" rel="noopener noreferrer" dir="ltr" className="break-all text-sm underline underline-offset-4">
                      {report.resource_url}
                    </a>
                  ) : null}
                  {report.notes ? (
                    <p className="whitespace-pre-line text-sm text-muted" dir="auto">
                      {report.notes}
                    </p>
                  ) : null}
                  {report.status === "pending" ? (
                    <ActionForm action={resolveReport} success={t("resolvedDone")} className="grid gap-4 sm:grid-cols-2">
                      <input type="hidden" name="report_id" value={report.id} />
                      <SelectField
                        name="action"
                        label={t("decision")}
                        options={(["replace_url", "mark_broken", "dismiss"] as const).map((value) => ({ value, label: t(`action.${value}`) }))}
                      />
                      <TextField name="new_url" type="url" dir="ltr" label={t("newUrl")} hint={t("newUrlHint")} placeholder="https://" />
                      <AreaField name="resolution_notes" label={t("notes")} rows={2} required className="sm:col-span-2" />
                      <SubmitButton className="justify-self-start"><Check aria-hidden /> {t("resolve")}</SubmitButton>
                    </ActionForm>
                  ) : null}
                </Disclosure>
              ))
            ) : (
              <p className="text-sm text-muted">{t(view === "pending" ? "noReports" : "noResolved")}</p>
            )}
          </div>
        </section>
        <Section icon={Scale}
          title={t("audits")}
          description={t("auditsBody")}
          actions={
            <ActionButton action={runAudit} variant="outline" size="sm" success={t("auditDone")}>
              <Play aria-hidden /> {t("runAudit")}
            </ActionButton>
          }
        >
          {audits.length ? (
            <div className="-mx-5 sm:-mx-6">
              <Table aria-label={t("audits")}>
                <THead>
                  <TR>
                    <TH>{t("date")}</TH>
                    <TH>{t("audited")}</TH>
                    <TH>{t("violations")}</TH>
                    <TH>{t("result")}</TH>
                  </TR>
                </THead>
                <TBody>
                  {audits.map((audit) => (
                    <TR key={audit.id}>
                      <TD mobileLabel={t("date")}>{f.dateTime(audit.audit_date)}</TD>
                      <TD mobileLabel={t("audited")}>{t("auditedValue", { resources: f.number(audit.total_resources_audited), skills: f.number(audit.skills_audited) })}</TD>
                      <TD mobileLabel={t("violations")}>{f.number(audit.violations_count)}</TD>
                      <TD mobileLabel={t("result")}>{audit.passed_neutrality_check === null ? t("nothing") : audit.passed_neutrality_check ? t("passed") : t("failed")}</TD>
                    </TR>
                  ))}
                </TBody>
              </Table>
            </div>
          ) : (
            <Alert tone="info">{t("noAudits")}</Alert>
          )}
        </Section>
        <Section icon={Globe} title={t("sources")} description={t("sourcesBody")}>
          <ul className="divide-y divide-line text-sm">
            {sources.map((source) => (
              <CourseSite key={source.key} source={source} />
            ))}
          </ul>
        </Section>
        <Section icon={ChartColumn} title={t("demand")} description={t("demandBody")}>
          <ActionForm action={recomputeDemand} success={t("demandDone")} className="flex flex-wrap items-end gap-3">
            <SelectField name="role_id" label={t("role")} options={roles.map((role) => ({ value: role.id, label: say.title(role) }))} className="min-w-56 flex-1" />
            <SubmitButton variant="outline"><RefreshCw aria-hidden /> {t("recompute")}</SubmitButton>
          </ActionForm>
        </Section>
      </div>
    </>
  );
}
