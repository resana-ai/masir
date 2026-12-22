import { Badge } from "@resana/ui/badge";
import { Button } from "@resana/ui/button";
import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { Scale, X } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { AppLink } from "@/components/app-link";
import { CourseMenu } from "@/components/course-menu";
import { FilterBar } from "@/components/filter-bar";
import { choice, pageOf, Pager, param } from "@/components/pager";
import { Pick } from "@/components/pick";
import { ProductFigure } from "@/components/product-figure";
import { ResourceRow } from "@/components/resource-row";
import { SavedSearches } from "@/components/saved-searches";
import { api } from "@/lib/api/client";
import { optional, unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { inLocale } from "@/lib/names";
import { ACCESS, FORMATS, LANGUAGES, LENGTHS, PRICES, RESOURCE_LEVELS, SIDE_BY_SIDE, SORTS } from "@/lib/options";
import { isId, pageLocale, type PageProps, titled } from "@/lib/page";
import { getMe } from "@/lib/session";

export const generateMetadata = titled("resources");

const SIZE = 15;

export default async function ResourcesPage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const sp = await searchParams;
  const t = await getTranslations("resources");
  const f = formatter(locale);
  const say = inLocale(locale);
  const page = pageOf(sp);
  const asked = param(sp, "skill_id") ?? "";
  const skill = isId(asked) ? asked : undefined;
  const client = await api();
  const picked = (param(sp, "pick") ?? "").split(",").filter(isId).slice(0, SIDE_BY_SIDE);
  const me = await getMe();
  const [found, sources, about, saved, searches] = await Promise.all([
    client.GET("/api/v1/resources", {
      params: {
        query: {
          q: param(sp, "q")?.slice(0, 120),
          skill_id: skill,
          source: param(sp, "source")?.slice(0, 40),
          max_price: Number(choice(sp, "cost", PRICES)) || undefined,
          max_hours: Number(choice(sp, "length", LENGTHS)) || undefined,
          min_rating: choice(sp, "rating", ["4"]) ? 4 : undefined,
          sort: choice(sp, "sort", SORTS),
          language: choice(sp, "language", LANGUAGES),
          format: choice(sp, "format", FORMATS),
          level: choice(sp, "level", RESOURCE_LEVELS),
          access_label: choice(sp, "access", ACCESS),
          free_only: param(sp, "cost") === "free",
          non_affiliate_only: param(sp, "links") === "plain",
          first_language: locale === "en" ? "en" : "fa",
          page,
          page_size: SIZE,
        },
      },
    }).then(unwrap),
    client.GET("/api/v1/course-sources").then(unwrap),
    skill ? client.GET("/api/v1/skills/{skill_id}/assessment", { params: { path: { skill_id: skill } } }).then(optional) : null,
    me ? client.GET("/api/v1/me/resources").then(optional) : null,
    me ? client.GET("/api/v1/me/library/searches").then(optional) : null,
  ]);
  const kept = new Set(saved?.map((one) => one.id));
  return (
    <>
      <div className="workspace-intro section-intro">
        <PageHeader title={t("title")} description={t("description")} />
        <ProductFigure panel scene="library" />
      </div>
      <FilterBar
        search={t("search")}
        selects={[
          ...(sources.length ? [{ name: "source", label: t("anySource"), options: sources.map((source) => ({ value: source.key, label: say.name(source) })) }] : []),
          { name: "language", label: t("anyLanguage"), options: LANGUAGES.map((value) => ({ value, label: t(`language.${value}`) })) },
          { name: "format", label: t("anyFormat"), options: FORMATS.map((value) => ({ value, label: t(`format.${value}`) })) },
          { name: "level", label: t("anyLevel"), options: RESOURCE_LEVELS.map((value) => ({ value, label: t(`level.${value}`) })) },
          { name: "access", label: t("anyAccess"), options: ACCESS.map((value) => ({ value, label: t(`access.${value}`) })) },
          { name: "cost", label: t("anyCost"), options: [{ value: "free", label: t("onlyFree") }, ...PRICES.map((value) => ({ value, label: t("upTo", { price: f.toman(Number(value)) }) }))] },
          { name: "length", label: t("anyLength"), options: LENGTHS.map((value) => ({ value, label: t("upToHours", { n: f.number(Number(value)) }) })) },
          { name: "rating", label: t("anyRating"), options: [{ value: "4", label: t("ratingFrom", { n: f.number(4) }) }] },
          { name: "links", label: t("anyLink"), options: [{ value: "plain", label: t("noAffiliate") }] },
          { name: "sort", label: t("sort.best"), options: SORTS.slice(1).map((value) => ({ value, label: t(`sort.${value}`) })) },
        ]}
      />
      {searches ? <SavedSearches searches={searches} /> : null}
      <div className="mb-3 flex flex-wrap items-center gap-3 text-sm text-muted">
        <span className="me-auto">{t("found", { n: f.number(found.total) })}</span>
        {about ? (
          <Badge tone="outline" className="h-8 gap-2">
            {t("forSkill", { skill: say.skill(about) })}
            <AppLink href="/resources" aria-label={t("allSkills")}>
              <X aria-hidden />
            </AppLink>
          </Badge>
        ) : null}
        {picked.length ? (
          <Button asChild size="sm" variant={picked.length > 1 ? "primary" : "outline"}>
            <AppLink href={`/resources/compare?ids=${picked.join(",")}`}>
              <Scale aria-hidden /> {t("compare", { n: f.number(picked.length) })}
            </AppLink>
          </Button>
        ) : null}
      </div>
      <Card>
        {found.resources.length ? (
          <ul className="divide-y divide-line">
            {found.resources.map((resource) => (
              <ResourceRow
                key={resource.id}
                resource={resource}
                actions={
                  <>
                    <Pick id={resource.id} title={resource.title} />
                    {me ? <CourseMenu id={resource.id} title={resource.title} saved={kept.has(resource.id)} /> : null}
                  </>
                }
              />
            ))}
          </ul>
        ) : (
          <EmptyState art="search" product={BRAND_ID} locale={f.locale} title={t("none")} description={t("noneBody")} />
        )}
      </Card>
      <Pager path="/resources" params={sp} page={page} pages={Math.ceil(found.total / SIZE)} />
      {sources.length ? (
        <p className="flex flex-wrap gap-x-4 gap-y-1 text-sm leading-6 text-muted">
          <span>{t("sources")}</span>
          {sources.map((source) => (
            <span key={source.key}>
              {source.status === "stopped"
                ? t("sourceStopped", { name: say.name(source), date: source.last_success ? f.date(source.last_success) : "—" })
                : source.last_success
                  ? t("sourceRead", { name: say.name(source), date: f.date(source.last_success) })
                  : t("sourceWaiting", { name: say.name(source) })}
            </span>
          ))}
        </p>
      ) : null}
    </>
  );
}
