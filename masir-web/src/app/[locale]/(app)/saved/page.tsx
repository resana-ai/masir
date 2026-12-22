import { Button } from "@resana/ui/button";
import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { Progress } from "@resana/ui/progress";
import { BookmarkX, BookOpen } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { ActionButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { FilterBar } from "@/components/filter-bar";
import { LibraryAdd } from "@/components/library-add";
import { choice, param } from "@/components/pager";
import { Disclosure } from "@/components/parts";
import { ProductFigure } from "@/components/product-figure";
import { ResourceRow } from "@/components/resource-row";
import { ViewTabs } from "@/components/view-tabs";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { saveResource } from "@/lib/mutations";
import { FORMATS, LIBRARY_SORTS, LIBRARY_STATES } from "@/lib/options";
import { pageLocale, type PageProps, titled } from "@/lib/page";

export const generateMetadata = titled("saved");

export default async function SavedPage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const sp = await searchParams;
  const own = param(sp, "view") === "own";
  const asked = {
    q: param(sp, "q")?.slice(0, 120),
    state: choice(sp, "state", LIBRARY_STATES),
    format: choice(sp, "format", FORMATS),
    sort: choice(sp, "sort", LIBRARY_SORTS),
  };
  const filtered = Boolean(asked.q || asked.state || asked.format);
  const t = await getTranslations("saved");
  const resources = await getTranslations("resources");
  const f = formatter(locale);
  const client = await api();
  const [saved, quota, library] = await Promise.all([
    client.GET("/api/v1/me/resources").then(unwrap),
    client.GET("/api/v1/me/quota").then(unwrap),
    client.GET("/api/v1/me/library", { params: { query: own ? asked : {} } }).then(unwrap),
  ]);
  const { limit } = quota.resource_saves;
  return (
    <>
      <div className="workspace-intro section-intro">
        <PageHeader
          title={own ? t("own") : t("title")}
          description={own ? t("ownDescription") : t("description")}
          meta={
            <span className="text-sm text-muted">
              {own ? t("ownCount", { n: f.number(library.length) }) : limit === null ? t("count", { n: f.number(saved.length) }) : t("quota", { n: f.number(saved.length), limit: f.number(limit) })}
            </span>
          }
        />
        <ProductFigure panel scene="library" />
      </div>
      <ViewTabs
        label={t("views")}
        current={own ? "own" : "saved"}
        items={[
          { value: "saved", label: t("title"), href: "/saved" },
          { value: "own", label: t("own"), href: "/saved?view=own" },
        ]}
      />
      {own ? (
        <div className="grid gap-5">
          <Disclosure title={t("add")} description={t("addBody")}>
            <LibraryAdd />
          </Disclosure>
          <FilterBar
            search={t("searchOwn")}
            selects={[
              { name: "state", label: t("anyState"), options: LIBRARY_STATES.map((value) => ({ value, label: t(`state.${value}`) })) },
              { name: "format", label: resources("anyFormat"), options: FORMATS.map((value) => ({ value, label: resources(`format.${value}`) })) },
              { name: "sort", label: t("sort.newest"), options: LIBRARY_SORTS.slice(1).map((value) => ({ value, label: t(`sort.${value}`) })) },
            ]}
          />
          <Card>
            {library.length ? (
              <ul className="divide-y divide-line">
                {library.map((item) => (
                  <li key={item.id} className="flex flex-wrap items-center gap-x-5 gap-y-3 p-4 sm:px-6">
                    <div className="min-w-0 flex-1 basis-64">
                      <AppLink href={`/saved/${item.id}`} className="font-medium hover:underline hover:underline-offset-4">
                        <bdi>{item.title}</bdi>
                      </AppLink>
                      <p className="mt-1 flex flex-wrap gap-x-3 text-sm text-muted">
                        {item.author ? <bdi>{item.author}</bdi> : null}
                        <span>{resources(`format.${item.format}`)}</span>
                        {item.certificate_url ? <span>{t("hasCertificate")}</span> : null}
                        {item.notes ? <span>{t("hasNotes")}</span> : null}
                      </p>
                    </div>
                    <Progress className="w-full sm:w-44" value={item.progress} label={t("progress")} valueText={f.percent(item.progress / 100)} />
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState art="document" product={BRAND_ID} locale={f.locale} title={filtered ? t("ownNone") : t("ownEmpty")} description={filtered ? resources("noneBody") : t("ownEmptyBody")} />
            )}
          </Card>
        </div>
      ) : (
      <Card>
        {saved.length ? (
          <ul className="divide-y divide-line">
            {saved.map((resource) => (
              <ResourceRow
                key={resource.id}
                resource={resource}
                actions={
                  <ActionButton
                    action={saveResource}
                    fields={{ resource_id: resource.id, is_saved: "false" }}
                    variant="ghost"
                    size="icon"
                    aria-label={t("remove", { title: resource.title })}
                    success={resources("unsaved")}
                  >
                    <BookmarkX aria-hidden />
                  </ActionButton>
                }
              />
            ))}
          </ul>
        ) : (
          <EmptyState
            art="document"
            product={BRAND_ID}
            locale={f.locale}
            title={t("empty")}
            description={t("emptyBody")}
            actions={
              <Button asChild>
                <AppLink href="/resources"><BookOpen aria-hidden /> {resources("title")}</AppLink>
              </Button>
            }
          />
        )}
      </Card>
      )}
    </>
  );
}
