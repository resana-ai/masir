import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { getTranslations } from "next-intl/server";
import { FilterBar } from "@/components/filter-bar";
import { choice, pageOf, Pager, param } from "@/components/pager";
import { ExerciseRow } from "@/components/practice";
import { ProductFigure } from "@/components/product-figure";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { EXERCISE_LEVELS, TOPICS } from "@/lib/options";
import { pageLocale, type PageProps, titled } from "@/lib/page";

export const generateMetadata = titled("practice");

const SIZE = 15;

/** Exercises of other sites by topic and level. Masir keeps their name and address, not their text. */
export default async function PracticePage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const sp = await searchParams;
  const t = await getTranslations("practice");
  const f = formatter(locale);
  const page = pageOf(sp);
  const found = unwrap(
    await (await api()).GET("/api/v1/exercises", {
      params: {
        query: { q: param(sp, "q")?.slice(0, 120), topic: choice(sp, "topic", TOPICS), level: choice(sp, "level", EXERCISE_LEVELS), page, page_size: SIZE },
      },
    }),
  );
  const asked = Boolean(param(sp, "q") ?? param(sp, "topic") ?? param(sp, "level"));
  return (
    <>
      <div className="workspace-intro section-intro">
        <PageHeader title={t("title")} description={t("description")} />
        <ProductFigure panel scene="library" />
      </div>
      <FilterBar
        search={t("search")}
        selects={[
          { name: "topic", label: t("anyTopic"), options: TOPICS.map((value) => ({ value, label: t(`topic.${value}`) })) },
          { name: "level", label: t("anyLevel"), options: EXERCISE_LEVELS.map((value) => ({ value, label: t(`level.${value}`) })) },
        ]}
      />
      <Card>
        {found.exercises.length ? (
          <ul className="divide-y divide-line px-4 py-1 sm:px-6">
            {found.exercises.map((exercise) => (
              <ExerciseRow key={exercise.id} exercise={exercise} locale={locale} />
            ))}
          </ul>
        ) : (
          <EmptyState art="search" product={BRAND_ID} locale={f.locale} title={asked ? t("none") : t("empty")} description={asked ? t("noneBody") : t("emptyBody")} />
        )}
      </Card>
      <Pager path="/practice" params={sp} page={page} pages={Math.ceil(found.total / SIZE)} />
    </>
  );
}
