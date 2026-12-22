import { Alert } from "@resana/ui/alert";
import { Badge } from "@resana/ui/badge";
import { Button } from "@resana/ui/button";
import { PageHeader } from "@resana/ui/page-header";
import { Progress } from "@resana/ui/progress";
import { SectionTitle } from "@resana/ui/section-title";
import { ArrowDown, ArrowUp, CalendarDays, Play } from "lucide-react";
import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { ActionButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { Facts, Section } from "@/components/parts";
import { ProductFigure } from "@/components/product-figure";
import { Status } from "@/components/status";
import { formatter } from "@/lib/format";
import { activateRoadmap, moveMilestone } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import { pageLocale, recordId, type RecordProps } from "@/lib/page";
import { getGoal } from "../../goals/[id]/goal";
import { getRoadmap } from "./roadmap";

export async function generateMetadata({ params }: RecordProps): Promise<Metadata> {
  return { title: (await getRoadmap(await recordId(params))).title };
}

export default async function RoadmapPage({ params }: RecordProps) {
  const locale = await pageLocale(params);
  const id = await recordId(params);
  const t = await getTranslations("roadmap");
  const goals = await getTranslations("goals");
  const f = formatter(locale);
  const say = inLocale(locale);
  const roadmap = await getRoadmap(id);
  const goal = await getGoal(roadmap.goal_id);
  const { milestones, summary } = roadmap;
  const open = roadmap.status === "draft" || roadmap.status === "active";
  const done = new Set(milestones.filter((one) => one.status === "completed" || one.status === "skipped").map((one) => one.id));
  return (
    <>
      <div className="workspace-intro section-intro">
        <PageHeader
          title={<bdi>{roadmap.title}</bdi>}
          breadcrumbs={[
            { label: goals("title"), href: "/goals" },
            { label: say.role(goal), href: `/goals/${goal.id}` },
            { label: t("version", { n: f.number(roadmap.version) }) },
          ]}
          renderLink={(crumb, children) => <AppLink href={crumb.href}>{children}</AppLink>}
          meta={
            <>
              <Status value={roadmap.status} />
              {roadmap.generation_mode === "full" ? <Badge tone="ai">{t("worded")}</Badge> : null}
            </>
          }
          actions={
            roadmap.status === "draft" ? (
              <ActionButton
                action={activateRoadmap}
                fields={{ roadmap_id: id }}
                success={t("started")}
                confirm={{ title: t("start"), description: t("startBody"), label: t("start") }}
              >
                <Play aria-hidden /> {t("start")}
              </ActionButton>
            ) : roadmap.status === "active" ? (
              <Button asChild>
                <AppLink href={`/week?goal=${goal.id}`}>
                  <CalendarDays aria-hidden /> {t("week")}
                </AppLink>
              </Button>
            ) : undefined
          }
        />
        <ProductFigure panel scene="roadmap" />
      </div>
      <div className="grid gap-5">
        {roadmap.status === "draft" ? (
          <Alert tone="info" title={t("draft")}>
            {t("draftBody")}
          </Alert>
        ) : null}
        <Section title={t("progress")}>
          <Progress value={roadmap.completion_percentage} aria-label={t("progress")} valueText={f.percent(roadmap.completion_percentage / 100)} />
          <Facts
            items={[
              [t("milestones"), f.number(summary.total_milestones)],
              [t("projects"), f.number(summary.total_practice_projects)],
              [t("hours"), t("range", { min: f.number(summary.estimated_total_hours_min), max: f.number(summary.estimated_total_hours_max) })],
              [t("weeks"), t("range", { min: f.number(roadmap.estimated_weeks_min), max: f.number(roadmap.estimated_weeks_max) })],
            ]}
          />
        </Section>
        <section className="grid gap-3">
          <SectionTitle className="font-semibold">{t("milestones")}</SectionTitle>
          <ol className="grid gap-3">
            {milestones.map((milestone, index) => {
              const waits = (milestone.prerequisite_milestone_ids ?? []).filter((one) => !done.has(one)).length;
              const previous = milestones[index - 1];
              const following = milestones[index + 1];
              const movable = open && milestone.status !== "completed";
              return (
                <li key={milestone.id} className="grid grid-cols-[2.25rem_minmax(0,1fr)] items-start gap-3 sm:grid-cols-[2.25rem_minmax(0,1fr)_5rem]">
                  <span
                    className={`mt-3 grid size-9 place-items-center rounded-full border text-sm font-semibold ${milestone.status === "completed" ? "border-fg bg-fg text-bg" : "border-line-strong bg-surface"}`}
                  >
                    {f.number(index + 1)}
                  </span>
                  <div className="relative grid gap-2 rounded-card border border-line bg-surface p-4 hover:border-line-strong">
                    <div className="flex flex-wrap items-center gap-2">
                      <AppLink href={`/roadmaps/${id}/${milestone.id}`} className="me-auto font-medium after:absolute after:inset-0">
                        <bdi>{milestone.title}</bdi>
                      </AppLink>
                      <Status value={milestone.status} />
                    </div>
                    <p className="text-sm leading-6 text-muted">{f.digits(say.outcome(milestone))}</p>
                    <p className="flex flex-wrap gap-x-4 text-xs text-muted">
                      <span>{t("hoursOf", { min: f.number(milestone.estimated_hours_min), max: f.number(milestone.estimated_hours_max) })}</span>
                      <span>{t("resources", { n: f.number(milestone.learning_resources?.length ?? 0) })}</span>
                      {waits ? <span>{t("waits", { n: f.number(waits) })}</span> : null}
                    </p>
                  </div>
                  <div className="col-start-2 flex gap-1 empty:hidden sm:col-start-3 sm:mt-2">
                    {movable && previous && previous.status !== "completed" ? (
                      <ActionButton
                        action={moveMilestone}
                        fields={{ roadmap_id: id, from: String(milestone.sequence_order), to: String(previous.sequence_order) }}
                        variant="ghost"
                        size="icon"
                        aria-label={t("up", { title: milestone.title })}
                      >
                        <ArrowUp aria-hidden />
                      </ActionButton>
                    ) : null}
                    {movable && following ? (
                      <ActionButton
                        action={moveMilestone}
                        fields={{ roadmap_id: id, from: String(milestone.sequence_order), to: String(following.sequence_order) }}
                        variant="ghost"
                        size="icon"
                        aria-label={t("down", { title: milestone.title })}
                      >
                        <ArrowDown aria-hidden />
                      </ActionButton>
                    ) : null}
                  </div>
                </li>
              );
            })}
          </ol>
        </section>
      </div>
    </>
  );
}
