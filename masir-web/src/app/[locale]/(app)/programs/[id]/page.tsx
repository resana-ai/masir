import { Alert } from "@resana/ui/alert";
import { BarList } from "@resana/ui/chart";
import { PageHeader } from "@resana/ui/page-header";
import { Table, TBody, TD, TH, THead, TR } from "@resana/ui/table";
import { Archive, Flag, Share2 } from "lucide-react";
import { redirect } from "next/navigation";
import { getTranslations } from "next-intl/server";
import { ActionButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { Facts, Section } from "@/components/parts";
import { Status } from "@/components/status";
import { getPathname } from "@/i18n/navigation";
import { call } from "@/lib/api/raw";
import type { components } from "@/lib/api/schema";
import { unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { closeCohort } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import { PRIVACY_FLOOR } from "@/lib/options";
import { pageLocale, recordId, type RecordProps, titled } from "@/lib/page";
import { getMe } from "@/lib/session";
import type { Cohort } from "@/lib/types";

type Analytics = components["schemas"]["CohortAnalyticsResponse"];
type Member = components["schemas"]["CohortMemberProgress"];

export const generateMetadata = titled("programs");

export default async function ProgramPage({ params }: RecordProps) {
  const locale = await pageLocale(params);
  const id = await recordId(params);
  const t = await getTranslations("programs");
  const f = formatter(locale);
  const say = inLocale(locale);
  const me = await getMe();
  if (!me?.is_org_admin || !me.org_id) redirect(getPathname({ href: "/programs", locale }));
  const org = me.org_id;
  const read = <T,>(path: string) => call<T>("GET", `/api/v1/org/cohorts${path}`, { org }).then(unwrap);
  const [cohorts, analytics, members] = await Promise.all([read<Cohort[]>(""), read<Analytics>(`/${id}/analytics`), read<Member[]>(`/${id}/members`)]);
  const cohort = cohorts.find((one) => one.id === id);
  const spread = Object.entries((analytics.milestone_distribution ?? {}) as Record<string, number | null>);
  const shown = spread.filter((cell): cell is [string, number] => cell[1] !== null);
  const skills = analytics.top_challenging_skills ?? [];
  return (
    <>
      <PageHeader
        title={<bdi>{analytics.cohort_name}</bdi>}
        breadcrumbs={[{ label: t("title"), href: "/programs" }, { label: <bdi>{analytics.cohort_name}</bdi> }]}
        renderLink={(crumb, children) => <AppLink href={crumb.href}>{children}</AppLink>}
        meta={cohort ? <Status value={cohort.status} /> : null}
        actions={
          cohort?.status === "active" ? (
            <ActionButton
              action={closeCohort}
              fields={{ cohort_id: id }}
              variant="outline"
              success={t("closed")}
              confirm={{ title: t("close"), description: t("closeBody"), label: t("close") }}
            >
              <Archive aria-hidden /> {t("close")}
            </ActionButton>
          ) : undefined
        }
      />
      <div className="grid items-start gap-5 lg:grid-cols-2">
        {cohort ? (
          <Section title={t("about")}>
            <Facts
              items={[
                [t("members"), t("of", { n: f.number(cohort.member_count), all: f.number(cohort.capacity) })],
                [t("role"), cohort.target_role ?? t("anyRole")],
                [t("until"), f.date(cohort.expires_at)],
              ]}
            />
          </Section>
        ) : null}
        <Section title={t("totals")}>
          {analytics.k_anonymity_satisfied ? (
            <Facts
              items={[
                [t("readiness"), analytics.average_readiness_percentage == null ? t("hidden") : f.percent(analytics.average_readiness_percentage / 100)],
                [t("activeWeek"), analytics.active_weekly_percentage == null ? t("hidden") : f.percent(analytics.active_weekly_percentage / 100)],
              ]}
            />
          ) : (
            <Alert tone="info" title={t("tooFew")}>
              {t("tooFewBody", { floor: f.number(PRIVACY_FLOOR) })}
            </Alert>
          )}
        </Section>
        {analytics.k_anonymity_satisfied ? (
          <>
            <Section icon={Flag} title={t("milestones")} description={shown.length < spread.length ? t("someHidden") : undefined}>
              <BarList caption={t("milestones")} data={shown.map(([label, value]) => ({ label: t("milestoneCount", { range: f.digits(label) }), value, display: f.number(value) }))} />
            </Section>
            <Section title={t("gaps")}>
              {skills.length ? (
                <BarList
                  caption={t("gaps")}
                  max={100}
                  data={skills.map((skill) => ({ label: say.skill(skill), value: skill.members_missing_percentage, display: f.percent(skill.members_missing_percentage / 100) }))}
                />
              ) : (
                <p className="text-sm text-muted">{t("gapsNone")}</p>
              )}
            </Section>
          </>
        ) : null}
        <Section icon={Share2} title={t("sharing")} description={t("sharingBody")} className="lg:col-span-2">
          {members.length ? (
            <div className="-mx-5 sm:-mx-6">
              <Table aria-label={t("sharing")}>
                <THead>
                  <TR>
                    <TH>{t("person")}</TH>
                    <TH>{t("readiness")}</TH>
                    <TH>{t("milestonesDone")}</TH>
                    <TH>{t("activeWeek")}</TH>
                  </TR>
                </THead>
                <TBody>
                  {members.map((member) => (
                    <TR key={member.user_id}>
                      <TD mobileLabel={t("person")}>
                        <code dir="ltr" className="text-xs">
                          {member.user_id}
                        </code>
                        <span className="block text-xs text-muted">{t("joined", { date: f.date(member.joined_at) })}</span>
                      </TD>
                      <TD mobileLabel={t("readiness")}>{member.readiness_percentage == null ? t("noGoal") : f.percent(member.readiness_percentage / 100)}</TD>
                      <TD mobileLabel={t("milestonesDone")}>{f.number(member.milestones_completed)}</TD>
                      <TD mobileLabel={t("activeWeek")}>{member.active_this_week ? t("yes") : t("no")}</TD>
                    </TR>
                  ))}
                </TBody>
              </Table>
            </div>
          ) : (
            <p className="text-sm text-muted">{t("sharingNone")}</p>
          )}
        </Section>
      </div>
    </>
  );
}
