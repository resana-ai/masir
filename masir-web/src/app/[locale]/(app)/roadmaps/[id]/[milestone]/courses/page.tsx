import { Badge } from "@resana/ui/badge";
import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { ArrowLeftRight, Plus, SlidersHorizontal, Trash2 } from "lucide-react";
import { notFound } from "next/navigation";
import { getTranslations } from "next-intl/server";
import { ActionButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { choice, param } from "@/components/pager";
import { ResourceRow } from "@/components/resource-row";
import { ViewTabs } from "@/components/view-tabs";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { chooseCourse, takeCourseOut } from "@/lib/mutations";
import { WANTS } from "@/lib/options";
import { isId, pageLocale, type Search, titled } from "@/lib/page";
import { getRoadmap } from "../../roadmap";

export const generateMetadata = titled("courses");

const SHOWN = 20;

/** The courses of the catalogue for one step: one more, or another in the place of one that is there. */
export default async function StepCoursesPage({
  params,
  searchParams,
}: {
  params: Promise<{ locale: string; id: string; milestone: string }>;
  searchParams: Promise<Search>;
}) {
  const locale = await pageLocale(params);
  const { id, milestone: wanted } = await params;
  if (!isId(id) || !isId(wanted)) notFound();
  const sp = await searchParams;
  const roadmap = await getRoadmap(id);
  const milestone = roadmap.milestones.find((one) => one.id === wanted);
  if (!milestone) notFound();
  const asked = param(sp, "instead_of");
  const old = milestone.learning_resources?.find((one) => one.resource_id === asked);
  const t = await getTranslations("courses");
  const f = formatter(locale);
  const here = `/roadmaps/${id}/${wanted}`;
  const client = await api();
  const every = param(sp, "every") === "1";
  const { learning: likes } = await client.GET("/api/v1/goals/{goal_id}", { params: { path: { goal_id: roadmap.goal_id } } }).then(unwrap);
  const chosen = Boolean(likes?.language || likes?.max_price != null || likes?.formats?.length);
  const options = unwrap(
    await client.GET("/api/v1/milestones/{milestone_id}/courses", {
      params: { path: { milestone_id: wanted }, query: { instead_of: old?.resource_id, first_language: f.locale, every } },
    }),
  );
  const view = old ? choice(sp, "want", WANTS) : undefined;
  const found = view ? options.filter((one) => one[view]) : options;
  const fields = { roadmap_id: id, milestone_id: wanted };
  const open = roadmap.status !== "abandoned" && milestone.status !== "completed" && milestone.status !== "skipped";
  return (
    <>
      <PageHeader
        title={old ? t("swapTitle") : t("title")}
        description={old ? t.rich("swapBody", { title: () => <bdi>{old.title}</bdi> }) : t("body")}
        breadcrumbs={[{ label: <bdi>{milestone.title}</bdi>, href: here }, { label: old ? t("swapTitle") : t("title") }]}
        renderLink={(crumb, children) => <AppLink href={crumb.href}>{children}</AppLink>}
        actions={
          old && open ? (
            <ActionButton
              action={takeCourseOut}
              fields={{ ...fields, resource_id: old.resource_id }}
              variant="outline"
              confirm={{ title: t("takeOut"), description: t("takeOutBody"), label: t("takeOut") }}
            >
              <Trash2 aria-hidden /> {t("takeOut")}
            </ActionButton>
          ) : undefined
        }
      />
      {chosen ? (
        <p className="mb-4 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
          <SlidersHorizontal aria-hidden className="size-4 text-muted" />
          <span>{t(every ? "everyShown" : "likesShown")}</span>
          <AppLink href={`${here}/courses?${new URLSearchParams({ ...(old ? { instead_of: old.resource_id } : {}), ...(every ? {} : { every: "1" }) })}`} className="font-medium underline underline-offset-4">
            {t(every ? "onlyLikes" : "showEvery")}
          </AppLink>
          <AppLink href={`/goals/${roadmap.goal_id}`} className="underline underline-offset-4">{t("changeLikes")}</AppLink>
        </p>
      ) : null}
      {old ? (
        <ViewTabs
          label={t("wants")}
          current={view ?? "all"}
          items={[
            { value: "all", label: t("all"), href: `${here}/courses?instead_of=${old.resource_id}${every ? "&every=1" : ""}` },
            ...WANTS.map((value) => ({ value, label: t(value), href: `${here}/courses?instead_of=${old.resource_id}&want=${value}${every ? "&every=1" : ""}` })),
          ]}
        />
      ) : null}
      <Card>
        {found.length ? (
          <ul className="divide-y divide-line">
            {found.slice(0, SHOWN).map(({ course, ...is }) => (
              <ResourceRow
                key={course.id}
                resource={course}
                actions={
                  <>
                    {old ? WANTS.filter((value) => is[value]).map((value) => <Badge key={value} tone="outline">{t(value)}</Badge>) : null}
                    {open ? (
                      <ActionButton
                        action={chooseCourse}
                        fields={{ ...fields, resource_id: course.id, ...(old ? { instead_of: old.resource_id } : {}) }}
                        variant="outline"
                        size="sm"
                        aria-label={t(old ? "swapThis" : "addThis", { title: course.title })}
                      >
                        {old ? <ArrowLeftRight aria-hidden /> : <Plus aria-hidden />}
                        {old ? t("swap") : t("add")}
                      </ActionButton>
                    ) : null}
                  </>
                }
              />
            ))}
          </ul>
        ) : (
          <EmptyState art="search" product={BRAND_ID} locale={f.locale} title={view ? t(`none.${view}`) : t("none.all")} description={view ? t("noneViewBody") : t("noneBody")} />
        )}
      </Card>
      {found.length > SHOWN ? (
        <p className="mt-4 text-sm">
          <AppLink href={`/resources?skill_id=${milestone.skill_ids[0]}`} className="font-medium underline underline-offset-4">
            {t("more", { n: f.number(found.length) })}
          </AppLink>
        </p>
      ) : null}
    </>
  );
}
