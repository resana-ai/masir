import { Alert } from "@resana/ui/alert";
import { Badge } from "@resana/ui/badge";
import { Button } from "@resana/ui/button";
import { CheckboxField } from "@resana/ui/checkbox";
import { Progress } from "@resana/ui/progress";
import { Eye, LoaderCircle, Plus, Route, X } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { ActionButton, ActionForm, SubmitButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { SelectField, TextField } from "@/components/form-field";
import { Refresh } from "@/components/live";
import { param } from "@/components/pager";
import { Section } from "@/components/parts";
import { Status } from "@/components/status";
import { api } from "@/lib/api/client";
import { optional, unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { createRoadmap, stopRoadmap } from "@/lib/mutations";
import { isId, pageLocale, recordId, type RecordProps, titled } from "@/lib/page";
import { getGoal } from "../goal";
import { GoalHead } from "../head";

export const generateMetadata = titled("roadmaps");

/** What became of the roadmap somebody just asked for. */
async function Job({ id, locale }: { id: string; locale: string }) {
  const job = optional(await (await api()).GET("/api/v1/jobs/{job_id}", { params: { path: { job_id: id } } }));
  if (!job) return null;
  const t = await getTranslations("roadmaps");
  const f = formatter(locale);
  if (job.status === "completed" && job.result_id) {
    return (
      <Alert
        tone="success"
        title={t("ready")}
        action={
          <Button asChild size="sm">
            <AppLink href={`/roadmaps/${job.result_id}`}><Eye aria-hidden /> {t("review")}</AppLink>
          </Button>
        }
      >
        {t("readyBody")}
        {job.ai_answered === false ? <p className="mt-1">{t("noAi")}</p> : null}
      </Alert>
    );
  }
  if (job.status === "cancelled") return <Alert tone="info">{t("stopped")}</Alert>;
  if (job.status === "failed") {
    const reason = `failed.${job.error_code}` as never;
    return (
      <Alert tone="danger" title={t("failedTitle")}>
        {job.error_code && t.has(reason) ? t(reason) : t("failed.other")}
      </Alert>
    );
  }
  return (
    <Section icon={LoaderCircle} title={t("making")} description={t("makingBody")}>
      <Refresh seconds={3} />
      <Progress value={job.progress_percentage} aria-label={t("making")} valueText={f.percent(job.progress_percentage / 100)} />
      <ActionButton
        action={stopRoadmap}
        fields={{ job_id: id }}
        variant="outline"
        size="sm"
        className="justify-self-start"
        success={t("stopped")}
        confirm={{ title: t("stop"), description: t("stopBody"), label: t("stop") }}
      >
        <X aria-hidden /> {t("stop")}
      </ActionButton>
    </Section>
  );
}

export default async function RoadmapsPage({ params, searchParams }: RecordProps) {
  const locale = await pageLocale(params);
  const id = await recordId(params);
  const job = param(await searchParams, "job");
  const t = await getTranslations("roadmaps");
  const f = formatter(locale);
  const client = await api();
  const [goal, roadmaps, gaps, quota] = await Promise.all([
    getGoal(id),
    client.GET("/api/v1/roadmaps", { params: { query: { goal_id: id } } }).then(unwrap),
    client.GET("/api/v1/goals/{goal_id}/gaps", { params: { path: { goal_id: id } } }).then(unwrap),
    client.GET("/api/v1/me/quota").then(unwrap),
  ]);
  const reviews = quota.roadmap_reviews;
  const used = roadmaps.length > 0 && reviews.remaining === 0;
  return (
    <>
      <GoalHead goal={goal} locale={locale} view="roadmaps" scene="roadmap" />
      <div className="grid gap-5">
        {job && isId(job) ? <Job id={job} locale={locale} /> : null}
        <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
          <Section icon={Route} title={t("mine")} description={roadmaps.length ? t("draftNote") : undefined}>
            {roadmaps.length ? (
              <ul className="-mx-5 -mb-5 divide-y divide-line border-t border-line sm:-mx-6 sm:-mb-6">
                {roadmaps.map((roadmap) => (
                  <li key={roadmap.id} className="relative grid gap-2 p-5 hover:bg-surface-2/60 sm:px-6">
                    <div className="flex flex-wrap items-center gap-2">
                      <AppLink href={`/roadmaps/${roadmap.id}`} className="me-auto font-medium after:absolute after:inset-0">
                        {t("version", { n: f.number(roadmap.version) })}
                      </AppLink>
                      {roadmap.generation_mode === "full" ? <Badge tone="ai">{t("worded")}</Badge> : null}
                      <Status value={roadmap.status} />
                    </div>
                    <p className="text-sm text-muted">
                      {t("line", {
                        milestones: f.number(roadmap.summary.total_milestones),
                        min: f.number(roadmap.estimated_weeks_min),
                        max: f.number(roadmap.estimated_weeks_max),
                        date: f.date(roadmap.created_at),
                      })}
                    </p>
                    <Progress size="sm" value={roadmap.completion_percentage} aria-label={t("done")} valueText={f.percent(roadmap.completion_percentage / 100)} />
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm leading-6 text-muted">{t("empty")}</p>
            )}
          </Section>
          <Section icon={Route} title={roadmaps.length ? t("again") : t("make")} description={t("makeBody")}>
            {goal.status !== "active" ? (
              <Alert tone="info">{t("notActive")}</Alert>
            ) : gaps.summary.gap_skills_count === 0 ? (
              <Alert tone="success">{t("noGaps")}</Alert>
            ) : used ? (
              <Alert tone="warning" title={t("used")}>
                {t("usedBody", { limit: f.number(reviews.limit ?? 0) })}
              </Alert>
            ) : (
              <ActionForm action={createRoadmap} className="grid gap-4">
                <input type="hidden" name="goal_id" value={id} />
                <SelectField
                  name="language"
                  field="language_preference"
                  label={t("language")}
                  defaultValue={locale}
                  options={[
                    { value: "fa", label: t("fa") },
                    { value: "en", label: t("en") },
                  ]}
                />
                <TextField name="max_weeks" label={t("maxWeeks")} hint={t("maxWeeksHint")} inputMode="numeric" />
                <CheckboxField name="projects" defaultChecked label={t("projects")} description={t("projectsBody")} />
                <CheckboxField name="ai" label={t("ai")} description={t("aiBody")} />
                <SubmitButton className="justify-self-start"><Plus aria-hidden /> {t("create")}</SubmitButton>
                <p className="text-xs leading-5 text-muted">
                  {roadmaps.length === 0
                    ? t("firstFree")
                    : reviews.limit === null
                      ? t("noLimit")
                      : t("left", { n: f.number(reviews.remaining ?? 0), limit: f.number(reviews.limit) })}
                </p>
              </ActionForm>
            )}
          </Section>
        </div>
      </div>
    </>
  );
}
