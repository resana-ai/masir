import { Alert } from "@resana/ui/alert";
import { Button } from "@resana/ui/button";
import { CheckboxField } from "@resana/ui/checkbox";
import { PageHeader } from "@resana/ui/page-header";
import { ArrowUpRight, Bell, BellOff, CalendarDays, Save } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { ActionButton, ActionForm, SubmitButton } from "@/components/action-form";
import { SelectField, TimeField } from "@/components/form-field";
import { Section } from "@/components/parts";
import { ProductFigure } from "@/components/product-figure";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { env } from "@/lib/env";
import { formatter } from "@/lib/format";
import { pauseReminders, saveReminders } from "@/lib/mutations";
import { CHANNELS, WEEKDAYS } from "@/lib/options";
import { pageLocale, type PageProps, titled } from "@/lib/page";
import { CalendarFeed } from "./calendar-feed";

export const generateMetadata = titled("reminders");

const KINDS = ["weekly_plan", "midweek", "summary"] as const;

export default async function RemindersPage({ params }: PageProps) {
  const locale = await pageLocale(params);
  const t = await getTranslations("reminders");
  const common = await getTranslations("common");
  const f = formatter(locale);
  const client = await api();
  const [settings, quota] = await Promise.all([
    client.GET("/api/v1/me/settings/notifications").then(unwrap),
    client.GET("/api/v1/me/quota").then(unwrap),
  ]);
  const sms = quota.sms_reminders;
  return (
    <>
      <div className="workspace-intro section-intro">
        <PageHeader
          title={t("title")}
          description={t("description")}
          actions={
            <>
            <Button asChild variant="ghost">
              <a href={`${env().OIDC_PUBLIC_ISSUER ?? env().OIDC_ISSUER}/account/notifications`} target="_blank" rel="noopener noreferrer">
                {t("where")} <ArrowUpRight aria-hidden className="rtl:-scale-x-100" />
              </a>
            </Button>
            <ActionButton
              action={pauseReminders}
              fields={{ pause: String(!settings.is_paused) }}
              variant="outline"
              success={settings.is_paused ? t("resumed") : t("pausedDone")}
            >
              <BellOff aria-hidden /> {settings.is_paused ? t("resume") : t("pause")}
            </ActionButton>
            </>
          }
        />
        <ProductFigure panel scene="reminders" />
      </div>
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <div className="grid gap-5">
          {settings.is_paused ? (
            <Alert tone="warning" title={t("paused")}>
              {t("pausedBody")}
            </Alert>
          ) : settings.backoff_mode === "monthly" ? (
            <Alert tone="info" title={t("backoff")}>
              {t("backoffBody", { n: f.number(settings.consecutive_unresponded ?? 0) })}
            </Alert>
          ) : null}
          <Section icon={Bell} title={t("settings")} description={t("tehran")}>
            <ActionForm action={saveReminders} success={common("saved")} className="grid gap-6">
              <div className="grid gap-4 sm:grid-cols-2">
                <SelectField
                  name="channel"
                  label={t("channel")}
                  hint={sms.limit === null ? undefined : t("smsLeft", { n: f.number(sms.remaining ?? 0), limit: f.number(sms.limit) })}
                  defaultValue={settings.channel}
                  options={CHANNELS.map((value) => ({ value, label: t(`channels.${value}`) }))}
                />
                <SelectField
                  name="locale"
                  label={t("language")}
                  defaultValue={settings.locale}
                  options={[
                    { value: "fa", label: t("fa") },
                    { value: "en", label: t("en") },
                  ]}
                />
              </div>
              {KINDS.map((kind) => (
                <fieldset key={kind} className="grid gap-3 border-t border-line pt-5 sm:grid-cols-[minmax(0,1.4fr)_1fr_1fr] sm:items-end">
                  <legend className="sr-only">{t(`kind.${kind}`)}</legend>
                  <CheckboxField name={`${kind}_enabled`} defaultChecked={settings[`${kind}_enabled`]} label={t(`kind.${kind}`)} description={t(`about.${kind}`)} />
                  <SelectField
                    name={`${kind}_weekday`}
                    label={t("day")}
                    defaultValue={String(settings[`${kind}_weekday`])}
                    options={WEEKDAYS.map((day) => ({ value: String(day), label: t(`days.${day}`) }))}
                  />
                  <TimeField name={`${kind}_time`} label={t("time")} defaultValue={settings[`${kind}_time`]?.slice(0, 5)} required />
                </fieldset>
              ))}
              <div className="grid gap-4 border-t border-line pt-5 sm:grid-cols-2">
                <TimeField name="quiet_hours_start" label={t("quietFrom")} defaultValue={settings.quiet_hours_start?.slice(0, 5)} required />
                <TimeField name="quiet_hours_end" label={t("quietTo")} hint={t("quietHint")} defaultValue={settings.quiet_hours_end?.slice(0, 5)} required />
              </div>
              <SubmitButton className="justify-self-start"><Save aria-hidden /> {common("save")}</SubmitButton>
            </ActionForm>
          </Section>
        </div>
        <Section icon={CalendarDays} title={t("feed")} description={t("feedBody")}>
          <CalendarFeed />
        </Section>
      </div>
    </>
  );
}
