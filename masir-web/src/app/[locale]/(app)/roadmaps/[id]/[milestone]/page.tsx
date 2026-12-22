import { Alert } from "@resana/ui/alert";
import { Button } from "@resana/ui/button";
import { PageHeader } from "@resana/ui/page-header";
import { ArrowLeftRight, BookOpen, CheckCheck, Info, Play, Plus, RotateCcw, Save, SkipForward } from "lucide-react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { ActionButton, ActionForm, SubmitButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { AreaField, TextField } from "@/components/form-field";
import { VitrinOffer } from "@/components/opportunities";
import { Disclosure, Facts, Section } from "@/components/parts";
import { PracticeOf } from "@/components/practice";
import { ProjectWork } from "@/components/project-work";
import { OpenResource } from "@/components/resource-row";
import { Status } from "@/components/status";
import { WorkspaceRefineFor } from "@/components/workspace-refine-for";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { completeMilestone, editMilestone, setMilestoneStatus } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import { isId, pageLocale } from "@/lib/page";
import { getRoadmap } from "../roadmap";

type Props = { params: Promise<{ locale: string; id: string; milestone: string }> };

async function load(params: Props["params"]) {
  const { id, milestone: wanted } = await params;
  if (!isId(id) || !isId(wanted)) notFound();
  const roadmap = await getRoadmap(id);
  const milestone = roadmap.milestones.find((one) => one.id === wanted);
  if (!milestone) notFound();
  return { roadmap, milestone };
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await load(params)).milestone.title };
}

export default async function MilestonePage({ params }: Props) {
  const locale = await pageLocale(params);
  const { roadmap, milestone } = await load(params);
  const t = await getTranslations("milestone");
  const common = await getTranslations("common");
  const resources = await getTranslations("resources");
  const f = formatter(locale);
  const fields = { roadmap_id: roadmap.id, milestone_id: milestone.id };
  const waits = roadmap.milestones.filter(
    (one) => milestone.prerequisite_milestone_ids?.includes(one.id) && one.status !== "completed" && one.status !== "skipped",
  );
  const active = roadmap.status === "active";
  const finished = milestone.status === "completed" || milestone.status === "skipped";
  const open = !finished && (active || roadmap.status === "draft");
  const here = `/roadmaps/${roadmap.id}/${milestone.id}`;
  return (
    <>
      <PageHeader
        title={<bdi>{milestone.title}</bdi>}
        description={f.digits(inLocale(locale).outcome(milestone))}
        breadcrumbs={[
          { label: <bdi>{roadmap.title}</bdi>, href: `/roadmaps/${roadmap.id}` },
          { label: t("step", { n: f.number(roadmap.milestones.indexOf(milestone) + 1) }) },
        ]}
        renderLink={(crumb, children) => <AppLink href={crumb.href}>{children}</AppLink>}
        meta={<Status value={milestone.status} />}
      />
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
        <div className="grid gap-5">
          <Section title={t("about")}>
            <p className="whitespace-pre-line text-sm leading-7" dir="auto">
              {f.digits(milestone.description)}
            </p>
            <Facts
              items={[
                [t("hours"), t("range", { min: f.number(milestone.estimated_hours_min), max: f.number(milestone.estimated_hours_max) })],
                [t("level"), f.number(milestone.target_skill_level)],
                ...(milestone.started_at ? [[t("startedAt"), f.date(milestone.started_at)] as [string, string]] : []),
                ...(milestone.completed_at ? [[t("completedAt"), f.date(milestone.completed_at)] as [string, string]] : []),
              ]}
            />
          </Section>
          <Section icon={BookOpen}
            title={t("resources")}
            actions={
              open ? (
                <Button asChild variant="outline" size="sm">
                  <AppLink href={`${here}/courses`}>
                    <Plus aria-hidden /> {t("addCourse")}
                  </AppLink>
                </Button>
              ) : undefined
            }
          >
            {milestone.learning_resources?.length ? (
              <ul className="grid gap-4">
                {milestone.learning_resources.map((resource) => (
                  <li key={resource.resource_id} className="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-4 last:border-0 last:pb-0">
                    <div className="min-w-0">
                      <AppLink href={`/resources/${resource.resource_id}`} className="font-medium hover:underline hover:underline-offset-4">
                        <bdi>{resource.title}</bdi>
                      </AppLink>
                      <p className="flex flex-wrap gap-x-3 text-sm text-muted">
                        <span>{resources.has(`language.${resource.language}` as never) ? resources(`language.${resource.language}` as never) : resource.language}</span>
                        {resource.estimated_hours ? <span>{resources("hours", { n: f.number(resource.estimated_hours) })}</span> : null}
                        <span>{resource.is_free ? resources("free") : t("paid")}</span>
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
                      {open ? (
                        <AppLink href={`${here}/courses?instead_of=${resource.resource_id}`} className="inline-flex min-h-6 items-center gap-1.5 text-sm font-medium underline underline-offset-4">
                          <ArrowLeftRight aria-hidden className="size-4" />
                          {t("swap")}
                        </AppLink>
                      ) : null}
                      <OpenResource url={resource.url} />
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted">{t("noResources")}</p>
            )}
          </Section>
          <Suspense fallback={null}>
            <PracticeOf roadmap={roadmap.id} milestone={milestone} open={open} locale={locale} />
          </Suspense>
          {(milestone.practice_projects ?? []).map((project) => (
            <ProjectWork key={project.id} project={project} open={open && active} locale={locale} />
          ))}
        </div>
        <div className="grid gap-4">
          {active ? (
            <Section title={finished ? t("finished") : t("progress")}>
              {waits.length ? (
                <Alert tone="info" title={t("waits")}>
                  <ul className="list-disc ps-4">
                    {waits.map((one) => (
                      <li key={one.id}>
                        <bdi>{one.title}</bdi>
                      </li>
                    ))}
                  </ul>
                </Alert>
              ) : null}
              {finished ? (
                <ActionButton
                  action={setMilestoneStatus}
                  fields={{ ...fields, status: "in_progress" }}
                  variant="outline"
                  className="justify-self-start"
                  confirm={{ title: t("reopen"), description: t("reopenBody"), label: t("reopen") }}
                >
                  <RotateCcw aria-hidden /> {t("reopen")}
                </ActionButton>
              ) : (
                <>
                  {milestone.status === "not_started" ? (
                    <ActionButton action={setMilestoneStatus} fields={{ ...fields, status: "in_progress" }} variant="outline" className="justify-self-start" success={t("started")}>
                      <Play aria-hidden className="rtl:rotate-180" /> {t("begin")}
                    </ActionButton>
                  ) : null}
                  <ActionForm action={completeMilestone} success={t("completed")} className="grid gap-3">
                    <input type="hidden" name="roadmap_id" value={roadmap.id} />
                    <input type="hidden" name="milestone_id" value={milestone.id} />
                    <TextField name="project_url" type="url" dir="ltr" label={t("projectUrl")} hint={t("projectUrlHint")} placeholder="https://" defaultValue={milestone.practice_projects?.find((one) => one.result_url)?.result_url ?? ""} />
                    <SubmitButton className="justify-self-start" disabled={waits.length > 0}>
                      <CheckCheck aria-hidden /> {t("complete")}
                    </SubmitButton>
                    <p className="text-xs leading-5 text-muted">{t("completeBody")}</p>
                  </ActionForm>
                  <ActionButton
                    action={setMilestoneStatus}
                    fields={{ ...fields, status: "skipped" }}
                    variant="ghost"
                    size="sm"
                    className="justify-self-start"
                    confirm={{ title: t("skip"), description: t("skipBody"), label: t("skip") }}
                  >
                    <SkipForward aria-hidden className="rtl:rotate-180" /> {t("skip")}
                  </ActionButton>
                </>
              )}
              {milestone.status === "completed" ? (
                <Suspense fallback={null}>
                  <VitrinOffer />
                </Suspense>
              ) : null}
            </Section>
          ) : (
            <Section icon={Info} title={t("notActive")} description={roadmap.status === "draft" ? t("draftBody") : t("closedBody")} />
          )}
          {active || roadmap.status === "draft" ? (
            <Disclosure title={t("edit")}>
              <ActionForm action={editMilestone} success={common("saved")} className="grid gap-4">
                <input type="hidden" name="roadmap_id" value={roadmap.id} />
                <input type="hidden" name="milestone_id" value={milestone.id} />
                <TextField name="title" label={t("title")} required maxLength={200} defaultValue={milestone.title} />
                <AreaField name="description" label={t("description")} required rows={5} defaultValue={milestone.description} />
                <WorkspaceRefineFor
                  target="description"
                  product={BRAND_ID}
                  surface="milestone.description"
                  locale={f.locale}
                  field={t("description")}
                  facts={{ title: milestone.title, outcome: inLocale(locale).outcome(milestone) }}
                  actions={["clearer", "shorten", "expand", "fix"]}
                />
                <div className="grid grid-cols-2 gap-3">
                  <TextField name="estimated_hours_min" label={t("min")} inputMode="numeric" required defaultValue={f.digits(milestone.estimated_hours_min)} />
                  <TextField name="estimated_hours_max" label={t("max")} inputMode="numeric" required defaultValue={f.digits(milestone.estimated_hours_max)} />
                </div>
                <SubmitButton variant="outline" className="justify-self-start">
                  <Save aria-hidden /> {common("save")}
                </SubmitButton>
              </ActionForm>
            </Disclosure>
          ) : null}
        </div>
      </div>
    </>
  );
}
