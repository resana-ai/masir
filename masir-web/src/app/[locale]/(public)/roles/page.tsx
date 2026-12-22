import { Badge } from "@resana/ui/badge";
import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { getTranslations } from "next-intl/server";
import { AppLink } from "@/components/app-link";
import { FilterBar } from "@/components/filter-bar";
import { choice, pageOf, Pager, param } from "@/components/pager";
import { ProductFigure } from "@/components/product-figure";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { inLocale } from "@/lib/names";
import { CATEGORIES, ROLE_LEVELS } from "@/lib/options";
import { pageLocale, type PageProps, titled } from "@/lib/page";

export const generateMetadata = titled("roles");

const SIZE = 12;

export default async function RolesPage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const sp = await searchParams;
  const t = await getTranslations("roles");
  const f = formatter(locale);
  const say = inLocale(locale);
  const page = pageOf(sp);
  const { roles, pagination } = unwrap(
    await (await api()).GET("/api/v1/roles", {
      params: {
        query: {
          q: param(sp, "q")?.slice(0, 200),
          level: choice(sp, "level", ROLE_LEVELS),
          category: choice(sp, "category", CATEGORIES),
          limit: SIZE,
          offset: (page - 1) * SIZE,
        },
      },
    }),
  );
  return (
    <>
      <div className="workspace-intro section-intro">
        <PageHeader title={t("title")} description={t("description")} />
        <ProductFigure panel scene="roles" />
      </div>
      <FilterBar
        search={t("search")}
        selects={[
          { name: "category", label: t("anyCategory"), options: CATEGORIES.map((value) => ({ value, label: t(`category.${value}`) })) },
          { name: "level", label: t("anyLevel"), options: ROLE_LEVELS.map((value) => ({ value, label: t(`level.${value}`) })) },
        ]}
      />
      {roles.length ? (
        <>
          <p className="mb-3 text-sm text-muted">{t("found", { n: f.number(pagination.total) })}</p>
          <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {roles.map((role) => (
              <li key={role.id} className="relative grid grid-rows-[auto_1fr_auto] gap-3 rounded-card border border-line bg-surface p-5 hover:border-line-strong hover:bg-surface-2/60">
                <h2 className="font-semibold">
                  <AppLink href={`/roles/${role.slug}`} className="after:absolute after:inset-0">
                    {say.title(role)}
                  </AppLink>
                </h2>
                <p className="line-clamp-2 text-sm leading-6 text-muted">{say.description(role)}</p>
                <div className="flex items-center justify-between gap-3 text-xs text-muted">
                  {t.has(`category.${role.category}` as never) ? t(`category.${role.category}` as never) : t("category.other")}
                  <Badge>{t(`level.${role.level}`)}</Badge>
                </div>
              </li>
            ))}
          </ul>
          <Pager path="/roles" params={sp} page={page} pages={Math.ceil(pagination.total / SIZE)} />
        </>
      ) : (
        <Card>
          <EmptyState art="search" product={BRAND_ID} locale={f.locale} title={t("none")} description={t("noneBody")} />
        </Card>
      )}
    </>
  );
}
