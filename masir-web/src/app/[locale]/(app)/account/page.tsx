import { Badge } from "@resana/ui/badge";
import { Button } from "@resana/ui/button";
import { PageHeader } from "@resana/ui/page-header";
import { Progress } from "@resana/ui/progress";
import { Bell, Building2, Download, Gauge, Link2, Plug, Save, Trash2 } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { ActionButton, ActionForm, SubmitButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { SelectField } from "@/components/form-field";
import { Section } from "@/components/parts";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { chooseWorkspace, deleteMyData, setConnection } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import { pageLocale, type PageProps, titled } from "@/lib/page";
import { getMe } from "@/lib/session";

export const generateMetadata = titled("account");

const METRICS = ["active_goals", "roadmap_reviews", "resource_saves", "sms_reminders"] as const;

export default async function AccountPage({ params }: PageProps) {
  const locale = await pageLocale(params);
  const t = await getTranslations("account");
  const evidence = await getTranslations("evidence");
  const common = await getTranslations("common");
  const f = formatter(locale);
  const say = inLocale(locale);
  const client = await api();
  const [me, plan, quota, connections, news] = await Promise.all([
    getMe(),
    client.GET("/api/v1/me/subscription").then(unwrap),
    client.GET("/api/v1/me/quota").then(unwrap),
    client.GET("/api/v1/me/connections").then(unwrap),
    client.GET("/api/v1/me/evidence/history", { params: { query: { limit: 5 } } }).then(unwrap).then((page) => page.items),
  ]);
  const names = plan.plan_name as Record<string, string>;
  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader title={t("title")} description={t("description")} />
      <div className="grid gap-5">
        <Section icon={Building2} title={t("workspace")} description={me?.orgs.length ? t("workspaceBody") : t("none")}>
          {me?.orgs.length ? (
            <ActionForm action={chooseWorkspace} success={common("saved")} className="flex flex-wrap items-end gap-3">
              <SelectField
                name="org_id"
                label={t("workspace")}
                defaultValue={me.org_id ?? undefined}
                options={me.orgs.map((org) => ({ value: org.id, label: org.name }))}
                className="min-w-56 flex-1"
              />
              <SubmitButton variant="outline"><Save aria-hidden /> {common("save")}</SubmitButton>
            </ActionForm>
          ) : null}
        </Section>
        <Section icon={Gauge}
          title={t("plan")}
          description={plan.source === "organization" ? t("fromOrg") : t("fromDefault")}
          actions={<Badge>{names[locale] ?? plan.plan_id}</Badge>}
        >
          <div className="grid gap-4 sm:grid-cols-2">
            {METRICS.map((metric) => {
              const { used, limit } = quota[metric];
              return limit === null ? (
                <p key={metric} className="flex justify-between gap-3 text-sm">
                  <span>{t(`metric.${metric}`)}</span>
                  <span className="text-muted">{t("noLimit", { n: f.number(used) })}</span>
                </p>
              ) : (
                <Progress
                  key={metric}
                  size="sm"
                  value={limit ? Math.min(100, (used / limit) * 100) : 100}
                  label={t(`metric.${metric}`)}
                  valueText={t("of", { n: f.number(used), all: f.number(limit) })}
                />
              );
            })}
          </div>
        </Section>
        <Section icon={Link2} title={t("connections")} description={t("connectionsBody")}>
          <ul className="divide-y divide-line">
            {connections.map(({ kind, enabled }) => (
              <li key={kind} className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                <div className="min-w-0 flex-1 basis-60">
                  <p className="text-sm font-medium">{t(`connection.${kind}`)}</p>
                  <p className="text-sm leading-6 text-muted">{t(`connectionBody.${kind}`)}</p>
                </div>
                <ActionButton
                  action={setConnection}
                  fields={{ kind, enabled: String(!enabled) }}
                  variant="outline"
                  size="sm"
                  success={enabled ? t("disconnected") : t("connected")}
                  aria-label={t(enabled ? "disconnectOne" : "connectOne", { name: t(`connection.${kind}`) })}
                  confirm={enabled ? { title: t("disconnect"), description: t("disconnectBody"), label: t("disconnect") } : undefined}
                >
                  <Plug aria-hidden /> {enabled ? t("disconnect") : t("connect")}
                </ActionButton>
              </li>
            ))}
          </ul>
        </Section>
        <Section icon={Bell} title={t("news")} description={t("newsBody")}
          actions={<Button asChild size="sm" variant="outline"><AppLink href="/evidence">{evidence("open")}</AppLink></Button>}>
          {news.length ? (
            <ul className="divide-y divide-line text-sm">
              {news.map((item) => (
                <li key={item.id} className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 py-3 first:pt-0 last:pb-0">
                  <div>
                    <p>{t(`source.${item.source}`)}</p>
                    {item.skill_name_en && item.skill_name_fa && item.level ? (
                      <p className="text-muted">{t("levelOf", { skill: say.skill({ skill_name_fa: item.skill_name_fa, skill_name_en: item.skill_name_en }), level: f.number(item.level) })}</p>
                    ) : null}
                    {item.url && /^https?:\/\//.test(item.url) ? (
                      <a href={item.url} rel="noreferrer" target="_blank" className="underline underline-offset-4">
                        {evidence("visit")}
                      </a>
                    ) : null}
                  </div>
                  <time dateTime={item.received_at} className="text-xs text-muted">
                    {f.dateTime(item.received_at)}
                  </time>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-muted">{t("newsNone")}</p>
          )}
        </Section>
        <Section icon={Download} title={t("export")} description={t("exportBody")}>
          <Button asChild variant="outline" className="justify-self-start">
            {/* a download from the route handler, not a page */}
            <a href="/api/export" download>
              <Download aria-hidden /> {t("export")}
            </a>
          </Button>
        </Section>
        <Section icon={Trash2} title={t("delete")} description={t("deleteBody")}>
          <ActionButton
            action={deleteMyData}
            variant="danger"
            className="justify-self-start"
            success={t("deleteDone")}
            confirm={{ title: t("delete"), description: t("deleteBody"), label: t("delete"), tone: "danger" }}
          >
            <Trash2 aria-hidden /> {t("delete")}
          </ActionButton>
        </Section>
      </div>
    </div>
  );
}
