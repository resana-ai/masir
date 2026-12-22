import { Alert } from "@resana/ui/alert";
import { Badge } from "@resana/ui/badge";
import { Card } from "@resana/ui/card";
import { PageHeader } from "@resana/ui/page-header";
import { SectionTitle } from "@resana/ui/section-title";
import { Bookmark, BookmarkCheck, Flag, GraduationCap, Star } from "lucide-react";
import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { cache, type ReactNode } from "react";
import { ActionButton, ActionForm, SubmitButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { AreaField, SelectField } from "@/components/form-field";
import { Disclosure, Facts, Section } from "@/components/parts";
import { Length, OpenResource, Price, ResourceRow } from "@/components/resource-row";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { rateResource, reportResource, saveResource, startCourse } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import { pageLocale, recordId, type RecordProps } from "@/lib/page";
import { getMe } from "@/lib/session";

const getResource = cache(async (id: string) =>
  unwrap(await (await api()).GET("/api/v1/resources/{resource_id}", { params: { path: { resource_id: id } } })),
);

export async function generateMetadata({ params }: RecordProps): Promise<Metadata> {
  return { title: (await getResource(await recordId(params))).title };
}

export default async function ResourcePage({ params }: RecordProps) {
  const locale = await pageLocale(params);
  const id = await recordId(params);
  const t = await getTranslations("resources");
  const common = await getTranslations("common");
  const f = formatter(locale);
  const client = await api();
  const [resource, alternatives, me] = await Promise.all([
    getResource(id),
    client.GET("/api/v1/resources/{resource_id}/alternatives", { params: { path: { resource_id: id } } }).then(unwrap),
    getMe(),
  ]);
  const saved = me ? unwrap(await client.GET("/api/v1/me/resources")).some((item) => item.id === id) : false;
  return (
    <>
      <PageHeader
        title={<bdi>{resource.title}</bdi>}
        description={resource.provider_name ? <bdi>{inLocale(locale).provider(resource)}</bdi> : undefined}
        breadcrumbs={[{ label: t("title"), href: "/resources" }, { label: <bdi>{resource.title}</bdi> }]}
        renderLink={(crumb, children) => <AppLink href={crumb.href}>{children}</AppLink>}
        meta={
          <>
            <Badge tone="outline">{t(`access.${resource.access_label}`)}</Badge>
            {resource.is_affiliate ? <Badge tone="outline">{t("affiliate")}</Badge> : null}
          </>
        }
        actions={
          <>
            {me && resource.status === "active" ? (
              <ActionButton action={startCourse} fields={{ resource_id: id }}>
                <GraduationCap aria-hidden /> {t("start")}
              </ActionButton>
            ) : null}
            {me ? (
              <ActionButton
                action={saveResource}
                fields={{ resource_id: id, is_saved: String(!saved) }}
                variant="outline"
                success={saved ? t("unsaved") : t("savedDone")}
              >
                {saved ? <BookmarkCheck aria-hidden /> : <Bookmark aria-hidden />}
                {saved ? t("unsave") : t("save")}
              </ActionButton>
            ) : null}
            <OpenResource url={resource.url} />
          </>
        }
      />
      <div className="grid gap-5">
        {resource.status === "active" ? null : (
          <Alert tone="warning" title={t(`state.${resource.status}`)}>
            {t("stateBody")}
          </Alert>
        )}
        <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
          <Section title={t("about")}>
            <Facts
              items={[
                [t("formatLabel"), t(`format.${resource.format}`)],
                [t("languageLabel"), t(`language.${resource.language}`)],
                [t("levelLabel"), resource.level ? t(`level.${resource.level}`) : t("levelUnknown")],
                ...(resource.teacher ? [[t("teacherLabel"), <bdi key="teacher">{resource.teacher}</bdi>] as [string, ReactNode]] : []),
                [t("lengthLabel"), <Length key="length" resource={resource} />],
                [t("costLabel"), <Price key="price" resource={resource} />],
                [t("accessLabel"), t(`accessBody.${resource.access_label}`)],
                ...(resource.last_checked ? [[t("checkedLabel"), f.date(resource.last_checked)] as [string, string]] : []),
                ...(resource.source_rating != null && resource.source_ratings_count
                  ? [[t("thereLabel"), t("rated", { rating: f.digits(resource.source_rating.toFixed(1)), n: f.number(resource.source_ratings_count) })] as [string, string]]
                  : []),
                [t("qualityLabel"), resource.quality_score == null ? t("qualityUnknown") : t("outOfFive", { n: f.number(resource.quality_score) })],
                [
                  t("ratingLabel"),
                  resource.community_rating != null && resource.ratings_count
                    ? t("rated", { rating: f.digits(resource.community_rating.toFixed(1)), n: f.number(resource.ratings_count) })
                    : t("ratingNone"),
                ],
              ]}
            />
          </Section>
          <div className="grid gap-4">
            {me ? (
              <>
                <Section icon={Star} title={t("rate")}>
                  <ActionForm action={rateResource} success={t("rateDone")} keep className="flex flex-wrap items-end gap-3">
                    <input type="hidden" name="resource_id" value={id} />
                    <SelectField
                      name="rating"
                      label={t("rateLabel")}
                      defaultValue="5"
                      options={[5, 4, 3, 2, 1].map((n) => ({ value: String(n), label: t("outOfFive", { n: f.number(n) }) }))}
                      className="min-w-32 flex-1"
                    />
                    <SubmitButton variant="outline"><Star aria-hidden /> {t("rateSave")}</SubmitButton>
                  </ActionForm>
                </Section>
                <Disclosure title={t("report")} description={t("reportBody")}>
                  <ActionForm action={reportResource} success={t("reportDone")} reset className="grid gap-3">
                    <input type="hidden" name="resource_id" value={id} />
                    <AreaField name="reason" label={t("reportReason")} rows={2} maxLength={500} />
                    <SubmitButton variant="outline" className="justify-self-start">
                      <Flag aria-hidden /> {t("reportSend")}
                    </SubmitButton>
                  </ActionForm>
                </Disclosure>
              </>
            ) : (
              <Section icon={Star} title={t("rate")} description={t("signInFirst")}>
                <a href={`/api/auth/login?returnTo=${encodeURIComponent(`${locale === "en" ? "/en" : ""}/resources/${id}`)}`} className="justify-self-start text-sm font-medium underline underline-offset-4">
                  {common("signIn")}
                </a>
              </Section>
            )}
          </div>
        </div>
        <section className="grid gap-3">
          <SectionTitle className="font-semibold">{t("alternatives")}</SectionTitle>
          {alternatives.length ? (
            <Card>
              <ul className="divide-y divide-line">
                {alternatives.map((item) => (
                  <ResourceRow key={item.id} resource={item} />
                ))}
              </ul>
            </Card>
          ) : (
            <p className="text-sm text-muted">{t("alternativesNone")}</p>
          )}
        </section>
      </div>
    </>
  );
}
