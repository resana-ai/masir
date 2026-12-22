import { BookOpen } from "lucide-react";
import { Button } from "@resana/ui/button";
import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { getTranslations } from "next-intl/server";
import type { ReactNode } from "react";
import { AppLink } from "@/components/app-link";
import { param } from "@/components/pager";
import { Length, OpenResource, Price } from "@/components/resource-row";
import { ViewTabs } from "@/components/view-tabs";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { inLocale } from "@/lib/names";
import { SIDE_BY_SIDE } from "@/lib/options";
import { isId, pageLocale, type PageProps, titled } from "@/lib/page";
import type { Resource } from "@/lib/types";

export const generateMetadata = titled("compare");

/** Two or three courses beside each other; "only differences" leaves out the lines that say the same. */
export default async function ComparePage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const sp = await searchParams;
  const t = await getTranslations("compare");
  const r = await getTranslations("resources");
  const f = formatter(locale);
  const say = inLocale(locale);
  const ids = [...new Set((param(sp, "ids") ?? "").split(",").filter(isId))].slice(0, SIDE_BY_SIDE);
  const differences = param(sp, "only") === "differences";
  const client = await api();
  const courses = ids.length > 1 ? unwrap(await client.GET("/api/v1/resources/compare", { params: { query: { ids } } })) : [];
  const here = `/resources/compare?ids=${ids.join(",")}`;
  const rated = (rating?: number | null, count?: number | null) =>
    rating != null && count ? r("rated", { rating: f.digits(rating.toFixed(1)), n: f.number(count) }) : r("ratingNone");
  const lines: { label: string; same: (one: Resource) => unknown; show: (one: Resource) => ReactNode }[] = [
    { label: t("site"), same: (one) => one.provider_name, show: (one) => <bdi>{say.provider(one)}</bdi> },
    { label: r("teacherLabel"), same: (one) => one.teacher ?? "", show: (one) => (one.teacher ? <bdi>{one.teacher}</bdi> : t("notSaid")) },
    { label: r("costLabel"), same: (one) => [one.is_free, one.price_toman, one.price_usd].join(), show: (one) => <Price resource={one} /> },
    { label: r("lengthLabel"), same: (one) => [one.duration_minutes, one.duration_hours].join(), show: (one) => <Length resource={one} /> },
    { label: r("levelLabel"), same: (one) => one.level ?? "", show: (one) => (one.level ? r(`level.${one.level}`) : r("levelUnknown")) },
    { label: r("languageLabel"), same: (one) => one.language, show: (one) => r(`language.${one.language}`) },
    { label: r("formatLabel"), same: (one) => one.format, show: (one) => r(`format.${one.format}`) },
    { label: r("thereLabel"), same: (one) => [one.source_rating, one.source_ratings_count].join(), show: (one) => rated(one.source_rating, one.source_ratings_count) },
    { label: r("ratingLabel"), same: (one) => [one.community_rating, one.ratings_count].join(), show: (one) => rated(one.community_rating, one.ratings_count) },
    { label: r("accessLabel"), same: (one) => one.access_label, show: (one) => r(`accessBody.${one.access_label}`) },
    { label: t("affiliate"), same: (one) => one.is_affiliate, show: (one) => (one.is_affiliate ? t("yes") : t("no")) },
    { label: t("read"), same: (one) => one.last_checked?.slice(0, 10) ?? "", show: (one) => (one.last_checked ? f.date(one.last_checked) : t("notRead")) },
  ];
  const shown = differences ? lines.filter((line) => new Set(courses.map((one) => String(line.same(one)))).size > 1) : lines;
  return (
    <>
      <PageHeader
        title={t("title")}
        description={t("description")}
        breadcrumbs={[{ label: r("title"), href: "/resources" }, { label: t("title") }]}
        renderLink={(crumb, children) => <AppLink href={crumb.href}>{children}</AppLink>}
      />
      {courses.length ? (
        <>
          <ViewTabs
            label={t("lines")}
            current={differences ? "differences" : "all"}
            items={[
              { value: "all", label: t("all"), href: here },
              { value: "differences", label: t("differences"), href: `${here}&only=differences` },
            ]}
          />
          <Card>
            <div tabIndex={0} role="region" aria-label={t("title")} className="overflow-x-auto">
              <table className="w-full min-w-xl table-fixed text-sm">
                <thead>
                  <tr className="border-b border-line align-top">
                    <td className="w-32 p-4 sm:w-44" />
                    {courses.map((one) => (
                      <th key={one.id} scope="col" className="p-4 text-start font-medium">
                        <AppLink href={`/resources/${one.id}`} className="underline-offset-4 hover:underline">
                          <bdi>{one.title}</bdi>
                        </AppLink>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {shown.map((line) => (
                    <tr key={line.label} className="align-top">
                      <th scope="row" className="p-4 text-start font-normal text-muted">
                        {line.label}
                      </th>
                      {courses.map((one) => (
                        <td key={one.id} className="p-4">
                          {line.show(one)}
                        </td>
                      ))}
                    </tr>
                  ))}
                  <tr>
                    <td className="p-4" />
                    {courses.map((one) => (
                      <td key={one.id} className="p-4">
                        <OpenResource url={one.url} />
                      </td>
                    ))}
                  </tr>
                </tbody>
              </table>
            </div>
          </Card>
          {differences && !shown.length ? <p className="mt-4 text-sm text-muted">{t("noDifference")}</p> : null}
        </>
      ) : (
        <Card>
          <EmptyState
            art="search"
            product={BRAND_ID}
            locale={f.locale}
            title={t("few")}
            description={t("fewBody")}
            actions={
              <Button asChild>
                <AppLink href="/resources"><BookOpen aria-hidden /> {r("title")}</AppLink>
              </Button>
            }
          />
        </Card>
      )}
    </>
  );
}
